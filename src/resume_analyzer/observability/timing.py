"""Latency measurement without recording document contents."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from time import perf_counter


@dataclass
class TimingResult:
    operation: str
    duration_ms: float = 0.0


@contextmanager
def timed(operation: str) -> Iterator[TimingResult]:
    """Measure elapsed time while retaining no sensitive input."""

    result = TimingResult(operation=operation)
    started = perf_counter()
    try:
        yield result
    finally:
        result.duration_ms = (perf_counter() - started) * 1000

