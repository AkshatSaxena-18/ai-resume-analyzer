"""Validation for untrusted uploaded files."""

from collections.abc import Mapping

from resume_analyzer.exceptions import DocumentValidationError

PDF_SIGNATURE = b"%PDF-"


def validate_pdf_upload(
    content: bytes,
    *,
    filename: str,
    max_size_bytes: int,
) -> None:
    """Validate inexpensive properties before handing bytes to a PDF parser."""

    if not content:
        raise DocumentValidationError("The uploaded file is empty.")
    if len(content) > max_size_bytes:
        raise DocumentValidationError("The uploaded file exceeds the size limit.")
    if not filename.lower().endswith(".pdf"):
        raise DocumentValidationError("Only PDF files are supported.")
    if not content.startswith(PDF_SIGNATURE):
        raise DocumentValidationError("The uploaded file is not a valid PDF document.")


def validate_file_metadata(
    metadata: Mapping[str, object],
    *,
    max_size_bytes: int,
) -> None:
    """Validate metadata from a UI upload before reading its bytes."""

    name = str(metadata.get("name", ""))
    size = metadata.get("size", 0)
    if not isinstance(size, int) or size < 0:
        raise DocumentValidationError("The uploaded file has invalid metadata.")
    if size > max_size_bytes:
        raise DocumentValidationError("The uploaded file exceeds the size limit.")
    if not name.lower().endswith(".pdf"):
        raise DocumentValidationError("Only PDF files are supported.")

