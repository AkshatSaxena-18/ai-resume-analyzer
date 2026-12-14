from io import BytesIO

import pytest
from pypdf import PdfWriter

from resume_analyzer.exceptions import DocumentExtractionError
from resume_analyzer.extraction.pdf import extract_pdf_text


def _pdf_bytes(text: str) -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    page.extract_text = lambda: text  # type: ignore[method-assign]
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_extract_pdf_rejects_image_only_content() -> None:
    with pytest.raises(DocumentExtractionError, match="No selectable text"):
        extract_pdf_text(_pdf_bytes(""))


def test_extract_pdf_rejects_page_limit() -> None:
    writer = PdfWriter()
    for _ in range(2):
        writer.add_blank_page(width=300, height=300)
    output = BytesIO()
    writer.write(output)

    with pytest.raises(DocumentExtractionError, match="page limit"):
        extract_pdf_text(output.getvalue(), max_pages=1)

