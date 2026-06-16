from app.services.llm_service import clean_llm_json_response


def test_clean_llm_json_response_removes_markdown_fence():
    response = """```json
{
  "field": "value"
}
```"""

    assert clean_llm_json_response(response) == '{\n  "field": "value"\n}'


def test_clean_llm_json_response_keeps_plain_json():
    response = '{"field":"value"}'

    assert clean_llm_json_response(response) == '{"field":"value"}'
