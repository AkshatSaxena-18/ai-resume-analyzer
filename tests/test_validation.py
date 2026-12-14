import pytest

from resume_analyzer.exceptions import DocumentValidationError
from resume_analyzer.extraction.validation import validate_pdf_upload


def test_validate_pdf_upload_rejects_wrong_extension() -> None:
    with pytest.raises(DocumentValidationError, match="Only PDF"):
        validate_pdf_upload(b"%PDF-1.7", filename="resume.txt", max_size_bytes=100)


def test_validate_pdf_upload_rejects_oversized_content() -> None:
    with pytest.raises(DocumentValidationError, match="size limit"):
        validate_pdf_upload(b"%PDF-1.7", filename="resume.pdf", max_size_bytes=3)

