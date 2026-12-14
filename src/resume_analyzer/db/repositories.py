"""Persistence operations for completed analyses."""

import json
import sqlite3
from datetime import datetime
from typing import Any

from resume_analyzer.analysis.skill_matching import SkillGapAnalysis
from resume_analyzer.models import AnalysisRecord, JobProfile, ResumeProfile


def save_analysis(
    connection: sqlite3.Connection,
    *,
    resume: ResumeProfile,
    job: JobProfile,
    gap_analysis: SkillGapAnalysis,
    model_name: str,
) -> int:
    """Persist structured results without storing the uploaded PDF."""

    record = AnalysisRecord(
        model_name=model_name,
        overall_score=gap_analysis.overall_score,
        status="completed",
    )
    cursor = connection.execute(
        """
        INSERT INTO analyses (
            created_at, model_name, overall_score, status,
            resume_profile_json, job_profile_json, skill_gap_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record.created_at.isoformat(),
            record.model_name,
            record.overall_score,
            record.status,
            _dump(resume),
            _dump(job),
            _dump(gap_analysis),
        ),
    )
    connection.commit()
    if cursor.lastrowid is None:
        raise RuntimeError("SQLite did not return the new analysis ID.")
    return cursor.lastrowid


def list_analysis_summaries(
    connection: sqlite3.Connection,
    *,
    limit: int = 20,
) -> list[AnalysisRecord]:
    """Return recent analysis metadata without loading full JSON payloads."""

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")
    rows = connection.execute(
        """
        SELECT id, created_at, model_name, overall_score, status
        FROM analyses ORDER BY created_at DESC LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [
        AnalysisRecord(
            id=row["id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            model_name=row["model_name"],
            overall_score=row["overall_score"],
            status=row["status"],
        )
        for row in rows
    ]


def get_analysis(connection: sqlite3.Connection, analysis_id: int) -> dict[str, Any] | None:
    """Return one complete analysis payload suitable for export."""

    row = connection.execute(
        """
        SELECT id, created_at, model_name, overall_score, status,
               resume_profile_json, job_profile_json, skill_gap_json
        FROM analyses WHERE id = ?
        """,
        (analysis_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "model_name": row["model_name"],
        "overall_score": row["overall_score"],
        "status": row["status"],
        "resume": json.loads(row["resume_profile_json"]),
        "job_description": json.loads(row["job_profile_json"]),
        "skill_gap_analysis": json.loads(row["skill_gap_json"]),
    }


def delete_analysis(connection: sqlite3.Connection, analysis_id: int) -> bool:
    """Delete one saved analysis and report whether it existed."""

    cursor = connection.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
    connection.commit()
    return cursor.rowcount == 1


def _dump(value: Any) -> str:
    return json.dumps(value.model_dump(mode="json"), separators=(",", ":"))

