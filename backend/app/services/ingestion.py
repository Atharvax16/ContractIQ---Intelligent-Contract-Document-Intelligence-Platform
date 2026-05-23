"""Document parsing — extract page-level text from PDF and DOCX files.

Heavy parsing libraries (PyMuPDF, python-docx) are imported lazily inside the
functions so that importing this module stays cheap (e.g. for the test suite).
"""
from __future__ import annotations

import io

from app.logging_config import get_logger
from app.models.document import FileType
from app.services.chunking import ParsedPage

logger = get_logger(__name__)


def parse_pdf(data: bytes) -> list[ParsedPage]:
    """Extract text from each page of a PDF using PyMuPDF."""
    import fitz  # PyMuPDF — lazy import

    pages: list[ParsedPage] = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for page_index, page in enumerate(doc, start=1):
            pages.append(
                ParsedPage(page_number=page_index, text=page.get_text("text"))
            )
    logger.info("Parsed PDF: %d page(s)", len(pages))
    return pages


def parse_docx(data: bytes) -> list[ParsedPage]:
    """Extract text from a DOCX file using python-docx.

    DOCX has no fixed page model, so the whole document is treated as page 1.
    """
    import docx  # python-docx — lazy import

    document = docx.Document(io.BytesIO(data))
    paragraphs = [p.text for p in document.paragraphs if p.text and p.text.strip()]
    text = "\n\n".join(paragraphs)
    logger.info("Parsed DOCX: %d paragraph(s)", len(paragraphs))
    return [ParsedPage(page_number=1, text=text)]


def parse_document(data: bytes, file_type: FileType) -> list[ParsedPage]:
    """Dispatch to the correct parser based on the document's file type."""
    if file_type == FileType.pdf:
        return parse_pdf(data)
    if file_type == FileType.docx:
        return parse_docx(data)
    raise ValueError(f"Unsupported file type: {file_type!r}")
