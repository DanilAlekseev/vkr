from io import BytesIO

import pytest
from docx import Document
from pypdf import PdfWriter

from app.services import text_extractor
from app.services.text_extractor import (
    EmptyTextError,
    UnsupportedFileTypeError,
    extract_text_from_file,
)


def make_docx_with_paragraph_and_table() -> bytes:
    document = Document()
    document.add_paragraph("Project name: LLM extractor")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Field"
    table.cell(0, 1).text = "Value"
    table.cell(1, 0).text = "Format"
    table.cell(1, 1).text = "JSON"

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def make_blank_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_extracts_utf8_txt_text():
    text = extract_text_from_file("example.txt", "Привет\nLLM".encode("utf-8"))

    assert text == "Привет\nLLM"


def test_extracts_cp1251_txt_text():
    text = extract_text_from_file("example.txt", "Заказчик".encode("cp1251"))

    assert text == "Заказчик"


def test_extracts_docx_paragraphs_and_table_cells():
    text = extract_text_from_file("report.docx", make_docx_with_paragraph_and_table())

    assert "Project name: LLM extractor" in text
    assert "Field" in text
    assert "Value" in text
    assert "Format" in text
    assert "JSON" in text


def test_rejects_unsupported_file_type():
    with pytest.raises(UnsupportedFileTypeError, match="Поддерживаются только"):
        extract_text_from_file("image.png", b"not text")


def test_rejects_empty_txt_after_decoding():
    with pytest.raises(EmptyTextError, match="не удалось извлечь текст"):
        extract_text_from_file("empty.txt", b"   \n\t")


def test_rejects_pdf_without_extractable_text_when_ocr_unavailable(monkeypatch):
    monkeypatch.setattr(text_extractor, "_is_ocr_available", lambda: False)

    with pytest.raises(EmptyTextError, match="OCR недоступен"):
        extract_text_from_file("blank.pdf", make_blank_pdf())


def test_uses_ocr_fallback_for_pdf_without_text_layer(monkeypatch):
    monkeypatch.setattr(text_extractor, "_is_ocr_available", lambda: True)
    monkeypatch.setattr(
        text_extractor,
        "_extract_pdf_text_with_ocr",
        lambda content: "Текст со сканированной страницы",
    )

    text = extract_text_from_file("scan.pdf", make_blank_pdf())

    assert text == "Текст со сканированной страницы"
