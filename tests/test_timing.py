from time import sleep

from resume_analyzer.observability import timed


def test_timed_records_duration_without_payload() -> None:
    with timed("unit-test") as result:
        sleep(0.001)

    assert result.operation == "unit-test"
    assert result.duration_ms > 0

