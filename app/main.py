from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.services.llm_service import extract_structured_data
from app.services.text_extractor import TextExtractionError, extract_text_from_file

app = FastAPI(title="LLM Data Extractor")

templates = Jinja2Templates(directory="app/templates")
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024


def page_context(**overrides):
    context = {
        "result": None,
        "filename": None,
        "file_format": None,
        "file_size": None,
        "text_length": None,
        "raw_text": None,
        "error": None,
        "supported_formats": "PDF, DOCX, TXT",
        "max_file_size": "10 МБ",
    }
    context.update(overrides)
    return context


def file_extension(filename: str) -> str:
    if "." not in filename:
        return "UNKNOWN"
    return filename.rsplit(".", 1)[-1].upper()


def format_file_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} Б"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} КБ".replace(".", ",")
    return f"{size_bytes / (1024 * 1024):.1f} МБ".replace(".", ",")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        page_context(),
    )


@app.post("/process", response_class=HTMLResponse)
async def process_file(request: Request, file: UploadFile = File(...)):
    content = await file.read()
    filename = file.filename or "uploaded_file"
    metadata = {
        "filename": filename,
        "file_format": file_extension(filename),
        "file_size": format_file_size(len(content)),
    }

    if len(content) > MAX_FILE_SIZE_BYTES:
        return templates.TemplateResponse(
            request,
            "index.html",
            page_context(
                **metadata,
                error="Размер файла превышает 10 МБ. Загрузите документ меньшего размера.",
            ),
        )

    try:
        text = extract_text_from_file(filename, content)
        result = extract_structured_data(text)
    except TextExtractionError as error:
        return templates.TemplateResponse(
            request,
            "index.html",
            page_context(**metadata, error=str(error)),
        )
    except Exception as error:
        return templates.TemplateResponse(
            request,
            "index.html",
            page_context(
                **metadata,
                error=f"Ошибка обработки файла: {error}",
            ),
        )

    return templates.TemplateResponse(
        request,
        "index.html",
        page_context(
            **metadata,
            result=result,
            raw_text=text,
            text_length=f"{len(text)} символов",
        ),
    )
