import pytest
from pydantic import ValidationError

from resume_analyzer.models import AnalysisRecord, ExtractionResult


def test_extraction_result_requires_text() -> None:
    with pytest.raises(ValidationError):
        ExtractionResult(text="", page_count=1, character_count=0)


def test_analysis_score_is_bounded() -> None:
    with pytest.raises(ValidationError):
        AnalysisRecord(model_name="test", overall_score=1.1)

