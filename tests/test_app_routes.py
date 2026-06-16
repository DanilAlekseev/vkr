from fastapi.testclient import TestClient

from app.main import app


def test_process_txt_file_renders_filename_and_result(monkeypatch):
    def fake_extract_structured_data(text: str) -> str:
        assert text == "hello"
        return '{"field":"value"}'

    monkeypatch.setattr("app.main.extract_structured_data", fake_extract_structured_data)

    client = TestClient(app)
    response = client.post(
        "/process",
        files={"file": ("sample.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 200
    assert "sample.txt" in response.text
    assert "TXT" in response.text
    assert "5 символов" in response.text
    assert "field" in response.text
    assert "value" in response.text


def test_process_unsupported_file_renders_user_friendly_error(monkeypatch):
    def fake_extract_structured_data(text: str) -> str:
        raise AssertionError("LLM must not be called for invalid files")

    monkeypatch.setattr("app.main.extract_structured_data", fake_extract_structured_data)

    client = TestClient(app)
    response = client.post(
        "/process",
        files={"file": ("image.png", b"not text", "image/png")},
    )

    assert response.status_code == 200
    assert "image.png" in response.text
    assert "Поддерживаются только PDF, DOCX и TXT" in response.text


def test_process_large_file_renders_user_friendly_error(monkeypatch):
    def fake_extract_structured_data(text: str) -> str:
        raise AssertionError("LLM must not be called for oversized files")

    monkeypatch.setattr("app.main.extract_structured_data", fake_extract_structured_data)

    client = TestClient(app)
    response = client.post(
        "/process",
        files={"file": ("large.txt", b"x" * (10 * 1024 * 1024 + 1), "text/plain")},
    )

    assert response.status_code == 200
    assert "large.txt" in response.text
    assert "Размер файла превышает 10 МБ" in response.text
