import os
import re
import requests
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")


def extract_structured_data(text: str) -> str:
    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY не найден в .env")

    prompt = f"""
Извлеки из текста структурированные данные.
Верни результат строго в формате JSON.
Не добавляй пояснений.

Текст:
{text}
"""

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://127.0.0.1:8000",
            "X-Title": "LLM Data Extractor",
        },
        json={
            "model": OPENROUTER_MODEL,
            "messages": [
                {"role": "system", "content": "Ты извлекаешь структурированные данные из документов и возвращаешь только JSON."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        },
        timeout=60,
    )

    if not response.ok:
        raise RuntimeError(
            f"Ошибка OpenRouter: {response.status_code}\n{response.text}"
        )

    data = response.json()
    return clean_llm_json_response(data["choices"][0]["message"]["content"])


def clean_llm_json_response(response_text: str) -> str:
    response_text = response_text.strip()
    fenced_match = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```",
        response_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if fenced_match:
        return fenced_match.group(1).strip()
    return response_text
