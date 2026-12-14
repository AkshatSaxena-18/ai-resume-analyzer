"""SQLite connection and schema initialization helpers."""

import sqlite3
from pathlib import Path


def connect(database_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with safe defaults for this application."""

    path = Path(database_path)
    if path != Path(":memory:"):
        path.parent.mkdir(parents=True, exist_ok=True)
    # Streamlit may rerun a cached resource from a different script thread.
    # SQLite access remains serialized by the application workflow, while this
    # flag prevents the default thread-affinity error during reruns.
    connection = sqlite3.connect(database_path, check_same_thread=False, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_schema(connection: sqlite3.Connection) -> None:
    """Create the initial schema idempotently."""

    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            model_name TEXT NOT NULL,
            overall_score REAL CHECK (
                overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 1)
            ),
            status TEXT NOT NULL,
            resume_profile_json TEXT NOT NULL DEFAULT '{}',
            job_profile_json TEXT NOT NULL DEFAULT '{}',
            skill_gap_json TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            analysis_id INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
            document_type TEXT NOT NULL,
            filename TEXT NOT NULL,
            content_hash TEXT NOT NULL,
            extracted_text TEXT NOT NULL,
            page_count INTEGER NOT NULL CHECK (page_count > 0)
        );
        """
    )
    existing_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(analyses)").fetchall()
    }
    for column in (
        "resume_profile_json",
        "job_profile_json",
        "skill_gap_json",
    ):
        if column not in existing_columns:
            connection.execute(
                f"ALTER TABLE analyses ADD COLUMN {column} TEXT NOT NULL DEFAULT '{{}}'"
            )
    connection.commit()

