from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import fitz

from app.utils.logging import get_logger

logger = get_logger(__name__)


class PDFLoadError(Exception):
    """Raised when a PDF cannot be opened or extracted."""


class ScannedPDFError(PDFLoadError):
    """Raised when a PDF contains no extractable text (scanned / image-only)."""


@dataclass
class PageContent:
    page_number: int
    text: str


MIN_EXTRACTABLE_CHARS = 20


def extract_pdf(pdf_path: Path) -> list[PageContent]:
    """Extract text from every page of a PDF while preserving page numbers."""
    if not pdf_path.exists():
        raise PDFLoadError(f"PDF file not found: {pdf_path.name}")

    try:
        document = fitz.open(pdf_path)
    except Exception as exc:
        raise PDFLoadError(f"Could not open PDF: {pdf_path.name}") from exc

    try:
        if document.needs_pass:
            raise PDFLoadError("Encrypted PDFs are not supported in this version.")

        pages: list[PageContent] = []
        total_chars = 0
        for index in range(document.page_count):
            page = document.load_page(index)
            text = (page.get_text("text") or "").strip()
            total_chars += len(text)
            pages.append(PageContent(page_number=index + 1, text=text))
    finally:
        document.close()

    if total_chars < MIN_EXTRACTABLE_CHARS:
        raise ScannedPDFError(
            "This PDF appears to be scanned or image-based. "
            "No text could be extracted; OCR is not implemented in V1."
        )

    logger.info(
        "pdf extracted",
        extra={"ctx_filename": pdf_path.name, "ctx_pages": len(pages), "ctx_chars": total_chars},
    )
    return pages