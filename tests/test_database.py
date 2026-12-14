from resume_analyzer.db.connection import connect, initialize_schema


def test_schema_is_idempotent() -> None:
    connection = connect(":memory:")
    initialize_schema(connection)
    initialize_schema(connection)

    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    assert [row[0] for row in tables] == ["analyses", "documents", "sqlite_sequence"]

