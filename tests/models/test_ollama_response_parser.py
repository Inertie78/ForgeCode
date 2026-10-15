# tests/models/test_ollama_response_parser.py

from forgecode.models.backends.ollama.response_parser import OllamaResponseParser


def test_response_parser_text():
    p = OllamaResponseParser()
    res = {"message": {"content": "hello"}}
    assert p.parse_text(res) == "hello"
