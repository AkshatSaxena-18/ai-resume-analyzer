"""Safe, text-first PDF extraction."""

from io import BytesIO

import pdfplumber
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from resume_analyzer.exceptions import DocumentExtractionError
from resume_analyzer.models import ExtractionResult

from .text_cleaning import normalize_text
from .validation import validate_pdf_upload


def extract_pdf_text(
    content: bytes,
    *,
    filename: str = "resume.pdf",
    max_size_bytes: int = 10 * 1024 * 1024,
    max_pages: int = 20,
) -> ExtractionResult:
    """Extract normalized text from a bounded PDF byte payload.

    The parser never writes the uploaded bytes to disk. ``pdfplumber`` is used
    as a layout-aware fallback when pypdf returns no usable text.
    """

    validate_pdf_upload(content, filename=filename, max_size_bytes=max_size_bytes)
    try:
        reader = PdfReader(BytesIO(content), strict=False)
        page_count = len(reader.pages)
        if page_count < 1:
            raise DocumentExtractionError("The PDF contains no pages.")
        if page_count > max_pages:
            raise DocumentExtractionError("The PDF exceeds the page limit.")
        if reader.is_encrypted:
            raise DocumentExtractionError("Encrypted PDFs are not supported.")
        raw_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except DocumentExtractionError:
        raise
    except (PdfReadError, OSError, ValueError) as exc:
        raise DocumentExtractionError("The PDF could not be read.") from exc

    text = normalize_text(raw_text)
    warnings: list[str] = []
    if not text:
        text = _extract_with_pdfplumber(content)
        if text:
            warnings.append("Text was extracted using the layout-aware fallback parser.")
    if not text:
        raise DocumentExtractionError(
            "No selectable text was found. This PDF may be scanned or image-only."
        )

    return ExtractionResult(
        text=text,
        page_count=page_count,
        character_count=len(text),
        warnings=tuple(warnings),
    )


def _extract_with_pdfplumber(content: bytes) -> str:
    """Best-effort fallback that intentionally returns no parser details."""

    try:
        with pdfplumber.open(BytesIO(content)) as pdf:
            raw_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    except (OSError, ValueError, pdfplumber.pdfminer.pdfdocument.PDFPasswordIncorrect):
        return ""
    return normalize_text(raw_text)

