"""Streamlit entry point for the resume analyzer."""

import json
import sqlite3

import streamlit as st

from resume_analyzer.analysis import analyze_skill_gaps
from resume_analyzer.config import get_settings
from resume_analyzer.db.connection import connect, initialize_schema
from resume_analyzer.db.repositories import (
    delete_analysis,
    get_analysis,
    list_analysis_summaries,
    save_analysis,
)
from resume_analyzer.exceptions import ResumeAnalyzerError
from resume_analyzer.extraction.pdf import extract_pdf_text
from resume_analyzer.extraction.validation import validate_file_metadata
from resume_analyzer.llm import GeminiAnalyzer
from resume_analyzer.observability import timed


@st.cache_resource
def get_database(database_path: str) -> sqlite3.Connection:
    connection = connect(database_path)
    initialize_schema(connection)
    return connection


def main() -> None:
    settings = get_settings()
    database = get_database(settings.database_path)
    st.set_page_config(page_title="AI Resume Analyzer", page_icon="📄", layout="wide")
    st.title("AI Resume and Job Description Analyzer")
    st.caption("Analyze resume evidence against a job description with explainable results.")

    with st.sidebar:
        st.subheader("Configuration")
        st.write(f"Gemini model: `{settings.gemini_model}`")
        st.write(f"Upload limit: `{settings.max_upload_mb} MB`")
        st.divider()
        st.subheader("Saved history")
        for summary in list_analysis_summaries(database, limit=10):
            score = "n/a" if summary.overall_score is None else f"{summary.overall_score:.0%}"
            st.caption(f"#{summary.id} · {score} · {summary.created_at:%Y-%m-%d %H:%M}")

    resume = st.file_uploader("Upload your resume", type=["pdf"])
    job_description = st.text_area("Paste the job description", height=220)
    save_history = st.checkbox("Save this analysis to local history", value=False)

    disabled = resume is None or not job_description.strip()
    if st.button("Extract and analyze", type="primary", disabled=disabled):
        assert resume is not None
        try:
            validate_file_metadata(
                {"name": resume.name, "size": resume.size},
                max_size_bytes=settings.max_upload_mb * 1024 * 1024,
            )
            with timed("pdf_extraction") as extraction_timing:
                extraction = extract_pdf_text(
                    resume.getvalue(),
                    filename=resume.name,
                    max_size_bytes=settings.max_upload_mb * 1024 * 1024,
                    max_pages=settings.max_pdf_pages,
                )
        except ResumeAnalyzerError as exc:
            st.error(str(exc))
        else:
            st.success(
                f"Extracted {extraction.character_count:,} characters from "
                f"{extraction.page_count} page(s) in {extraction_timing.duration_ms:.0f} ms."
            )
            if extraction.warnings:
                for warning in extraction.warnings:
                    st.warning(warning)
            with st.expander("Review extracted resume text"):
                st.text(extraction.text)
            try:
                with timed("gemini_analysis") as analysis_timing:
                    analyzer = GeminiAnalyzer(settings)
                    resume_profile = analyzer.analyze_resume(extraction.text)
                    job_profile = analyzer.analyze_job_description(job_description)
                    gap_analysis = analyze_skill_gaps(resume_profile, job_profile)
            except ResumeAnalyzerError as exc:
                st.error(str(exc))
            else:
                st.subheader("Extracted analysis")
                st.write(f"Resume skills found: {len(resume_profile.skills)}")
                st.write(f"Required job skills found: {len(job_profile.required_skills)}")
                st.write(f"Preferred job skills found: {len(job_profile.preferred_skills)}")
                st.metric("Explainable skill match", f"{gap_analysis.overall_score:.0%}")
                st.caption(f"Analysis completed in {analysis_timing.duration_ms:.0f} ms.")
                payload = {
                    "resume": resume_profile.model_dump(mode="json"),
                    "job_description": job_profile.model_dump(mode="json"),
                    "skill_gap_analysis": gap_analysis.model_dump(mode="json"),
                }
                if save_history:
                    analysis_id = save_analysis(
                        database,
                        resume=resume_profile,
                        job=job_profile,
                        gap_analysis=gap_analysis,
                        model_name=settings.gemini_model,
                    )
                    st.success(f"Analysis saved locally as #{analysis_id}.")
                if gap_analysis.missing_required:
                    st.warning(
                        "Missing required skills: "
                        + ", ".join(match.job_skill.name for match in gap_analysis.missing_required)
                    )
                st.json(payload)
                st.download_button(
                    "Download analysis JSON",
                    data=json.dumps(payload, indent=2),
                    file_name="resume-analysis.json",
                    mime="application/json",
                )

    with st.expander("Manage saved history"):
        selected_id = st.number_input("Analysis ID", min_value=1, step=1, value=1)
        if st.button("Load saved analysis"):
            saved = get_analysis(database, int(selected_id))
            if saved is None:
                st.warning("No saved analysis exists with that ID.")
            else:
                st.json(saved)
        if st.button("Delete saved analysis"):
            if delete_analysis(database, int(selected_id)):
                st.success("Saved analysis deleted.")
            else:
                st.warning("No saved analysis exists with that ID.")


if __name__ == "__main__":
    main()

