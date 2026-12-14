import sqlite3

import pytest

from resume_analyzer.analysis.skill_matching import analyze_skill_gaps
from resume_analyzer.db.connection import initialize_schema
from resume_analyzer.db.repositories import (
    delete_analysis,
    get_analysis,
    list_analysis_summaries,
    save_analysis,
)
from resume_analyzer.models import JobProfile, ResumeProfile, Skill


def test_save_list_get_and_delete_analysis() -> None:
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    initialize_schema(connection)
    resume = ResumeProfile(skills=(Skill(name="Python"),))
    job = JobProfile(required_skills=(Skill(name="Python"),))
    gap = analyze_skill_gaps(resume, job)

    analysis_id = save_analysis(
        connection,
        resume=resume,
        job=job,
        gap_analysis=gap,
        model_name="test-model",
    )

    summaries = list_analysis_summaries(connection)
    payload = get_analysis(connection, analysis_id)
    assert summaries[0].id == analysis_id
    assert summaries[0].overall_score == 1.0
    assert payload is not None
    assert payload["resume"]["skills"][0]["name"] == "Python"
    assert delete_analysis(connection, analysis_id) is True
    assert get_analysis(connection, analysis_id) is None


def test_list_limit_is_bounded() -> None:
    connection = sqlite3.connect(":memory:")
    initialize_schema(connection)

    with pytest.raises(ValueError, match="between 1 and 100"):
        list_analysis_summaries(connection, limit=0)

