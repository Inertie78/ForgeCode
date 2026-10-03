# tests/models/backends/ollama/response_parser/test_text_parser.py

from __future__ import annotations

from forgecode.models.backends.ollama.response_parser.text_parser import (
    parse_text,
)


# ---------------------------------------------------------------------------
# CAS LIMITES
# ---------------------------------------------------------------------------


def test_none_returns_empty():
    assert parse_text(None) == ""


def test_string_returns_empty():
    # text_extractor retourne "" pour les strings brutes
    assert parse_text("hello") == ""


def test_int_returns_empty():
    assert parse_text(42) == ""


def test_empty_dict_returns_empty():
    assert parse_text({}) == ""


# ---------------------------------------------------------------------------
# FORMAT OLLAMA
# ---------------------------------------------------------------------------


def test_ollama_message_content(ollama_simple_response):
    assert parse_text(ollama_simple_response) == "hello"


def test_ollama_response_with_special_tokens(
    ollama_response_with_special_tokens,
):
    # Les special tokens sont nettoyés
    assert (
        parse_text(ollama_response_with_special_tokens) == "hello"
    )


def test_ollama_dict_with_content():
    res = {"content": "direct content"}
    assert parse_text(res) == "direct content"


def test_ollama_dict_with_response():
    res = {"response": "response field"}
    assert parse_text(res) == "response field"


# ---------------------------------------------------------------------------
# FORMAT OPENAI
# ---------------------------------------------------------------------------


def test_openai_choices_response(openai_choices_response):
    assert parse_text(openai_choices_response) == "world"


# ---------------------------------------------------------------------------
# CAS AVANCÉS
# ---------------------------------------------------------------------------


def test_list_of_chunks():
    res = [
        {"message": {"content": "part1"}},
        {"message": {"content": "part2"}},
    ]
    assert parse_text(res) == "part1part2"


def test_empty_content_returns_empty():
    assert parse_text({"message": {"content": ""}}) == ""


def test_none_content_returns_empty():
    assert parse_text({"message": {"content": None}}) == ""
