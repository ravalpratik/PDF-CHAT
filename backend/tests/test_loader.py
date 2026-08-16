from __future__ import annotations

import fitz
import pytest

from app.rag.loader import PDFLoadError, ScannedPDFError, extract_pdf


def create_image_only_pdf(path):
    document = fitz.open()
    page = document.new_page()
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 50, 50))
    page.insert_image(fitz.Rect(0, 0, 100, 100), pixmap=pixmap)
    document.save(str(path))
    document.close()
    return path


def test_extract_pdf_preserves_page_numbers(tmp_path):
    from tests.conftest import create_pdf

    pdf = create_pdf(tmp_path / "doc.pdf", ["Hello page one.", "Hello page two.", "Hello page three."])
    pages = extract_pdf(pdf)
    assert [page.page_number for page in pages] == [1, 2, 3]
    assert "page one" in pages[0].text
    assert "page three" in pages[2].text


def test_empty_page_is_preserved(tmp_path):
    from tests.conftest import create_pdf

    pdf = create_pdf(tmp_path / "doc.pdf", ["This is the only page with some content.", ""])
    pages = extract_pdf(pdf)
    assert len(pages) == 2
    assert pages[1].text == ""


def test_image_only_pdf_raises_scanned_error(tmp_path):
    document = create_image_only_pdf(tmp_path / "scanned.pdf")
    with pytest.raises(ScannedPDFError):
        extract_pdf(document)


def test_missing_file_raises(tmp_path):
    with pytest.raises(PDFLoadError):
        extract_pdf(tmp_path / "does-not-exist.pdf")