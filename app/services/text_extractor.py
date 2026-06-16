from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from docx import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = (".txt", ".docx", ".pdf")
OCR_LANGUAGES = os.getenv("OCR_LANGUAGES", "rus+eng")


class TextExtractionError(Exception):
    """Base error for user-facing text extraction failures."""


class UnsupportedFileTypeError(TextExtractionError):
    pass


class EmptyTextError(TextExtractionError):
    pass


def extract_text_from_file(filename: str, content: bytes) -> str:
    filename = filename.lower()

    if filename.endswith(".txt"):
        text = _extract_from_txt(content)
        return _ensure_text(text)

    if filename.endswith(".docx"):
        text = _extract_from_docx(content)
        return _ensure_text(text)

    if filename.endswith(".pdf"):
        text = _extract_from_pdf(content)
        if text.strip():
            return _ensure_text(text)
        if not _is_ocr_available():
            raise EmptyTextError(
                "Из PDF не удалось извлечь текстовый слой, а OCR недоступен. "
                "Установите Tesseract OCR для обработки сканированных PDF."
            )
        return _ensure_text(_extract_pdf_text_with_ocr(content))

    raise UnsupportedFileTypeError(
        "Неподдерживаемый формат файла. Поддерживаются только PDF, DOCX и TXT."
    )


def _extract_from_txt(content: bytes) -> str:
    for encoding in ("utf-8", "cp1251"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="ignore")


def _extract_from_docx(content: bytes) -> str:
    document = Document(BytesIO(content))
    chunks = [p.text.strip() for p in document.paragraphs if p.text.strip()]

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                chunks.append(" | ".join(cells))

    return "\n".join(chunks)


def _extract_from_pdf(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))
    pages_text = []
    for page in reader.pages:
        text = page.extract_text()
        if text and text.strip():
            pages_text.append(text.strip())
    return "\n".join(pages_text)


def _is_ocr_available() -> bool:
    return shutil.which("pdftoppm") is not None and shutil.which("tesseract") is not None


def _extract_pdf_text_with_ocr(content: bytes) -> str:
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        pdf_path = temp_path / "input.pdf"
        image_prefix = temp_path / "page"
        pdf_path.write_bytes(content)

        _run_command(
            [
                "pdftoppm",
                "-png",
                "-r",
                "200",
                str(pdf_path),
                str(image_prefix),
            ],
            "Не удалось подготовить PDF для OCR.",
        )

        page_images = sorted(temp_path.glob("page-*.png"))
        if not page_images:
            return ""

        pages_text = []
        for image_path in page_images:
            result = _run_command(
                [
                    "tesseract",
                    str(image_path),
                    "stdout",
                    "-l",
                    OCR_LANGUAGES,
                ],
                "Не удалось выполнить OCR для PDF.",
            )
            text = result.stdout.strip()
            if text:
                pages_text.append(text)

    return "\n".join(pages_text)


def _run_command(command: list[str], error_message: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        details = getattr(exc, "stderr", "") or str(exc)
        raise EmptyTextError(f"{error_message} {details}".strip()) from exc


def _ensure_text(text: str) -> str:
    text = text.strip()
    if not text:
        raise EmptyTextError(
            "Из файла не удалось извлечь текст. Проверьте, что документ содержит распознаваемый текст."
        )
    return text
