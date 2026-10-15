# tests/models/test_llama_response_parser.py

from forgecode.models.backends.llama_cpp.response_parser import LlamaCppParser


def test_llama_parser_text():
    p = LlamaCppParser()
    res = {"choices": [{"text": "hello"}]}
    assert p.parse_text(res) == "hello"
