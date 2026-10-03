# tests/models/backends/ollama/response_parser/test_parser.py

from __future__ import annotations

from forgecode.models.core.base import ToolCall
from forgecode.models.backends.ollama.response_parser import OllamaResponseParser


# ---------------------------------------------------------------------------
# INIT
# ---------------------------------------------------------------------------


def test_parser_instantiable():
    parser = OllamaResponseParser()
    assert parser is not None


# ---------------------------------------------------------------------------
# clean_text
# ---------------------------------------------------------------------------


def test_clean_text_static():
    # Méthode statique accessible sans instance
    assert OllamaResponseParser.clean_text("<|im_end|>hi") == "hi"


def test_clean_text_via_instance():
    parser = OllamaResponseParser()
    assert parser.clean_text("<|im_start|>hello<|im_end|>") == "hello"


def test_clean_text_none():
    parser = OllamaResponseParser()
    assert parser.clean_text(None) == ""


# ---------------------------------------------------------------------------
# parse_text
# ---------------------------------------------------------------------------


def test_parse_text_ollama(ollama_simple_response):
    parser = OllamaResponseParser()
    assert parser.parse_text(ollama_simple_response) == "hello"


def test_parse_text_openai(openai_choices_response):
    parser = OllamaResponseParser()
    assert parser.parse_text(openai_choices_response) == "world"


def test_parse_text_with_special_tokens(
    ollama_response_with_special_tokens,
):
    parser = OllamaResponseParser()
    result = parser.parse_text(ollama_response_with_special_tokens)
    assert result == "hello"


def test_parse_text_none():
    parser = OllamaResponseParser()
    assert parser.parse_text(None) == ""


# ---------------------------------------------------------------------------
# parse_tool_calls
# ---------------------------------------------------------------------------


def test_parse_tool_calls_ollama(ollama_tool_call_response):
    parser = OllamaResponseParser()
    calls = parser.parse_tool_calls(ollama_tool_call_response)

    assert len(calls) == 1
    assert isinstance(calls[0], ToolCall)
    assert calls[0].name == "read_file"


def test_parse_tool_calls_openai(openai_tool_call_response):
    parser = OllamaResponseParser()
    calls = parser.parse_tool_calls(openai_tool_call_response)

    assert len(calls) == 1
    assert calls[0].name == "write_file"


def test_parse_tool_calls_empty():
    parser = OllamaResponseParser()
    assert parser.parse_tool_calls({}) == []


def test_parse_tool_calls_none():
    parser = OllamaResponseParser()
    assert parser.parse_tool_calls(None) == []


# ---------------------------------------------------------------------------
# update_stats
# ---------------------------------------------------------------------------


def test_update_stats_ollama(ollama_stats_response):
    parser = OllamaResponseParser()
    stats = {}
    parser.update_stats(stats, ollama_stats_response, 0)

    assert stats["prompt_tokens"] == 10
    assert stats["completion_tokens"] == 5
    assert stats["context_window"] == 4096


def test_update_stats_default_context():
    parser = OllamaResponseParser()
    stats = {}
    parser.update_stats(stats, {}, 2048)

    assert stats["context_window"] == 2048


def test_update_stats_invalid_stats():
    parser = OllamaResponseParser()
    # Ne doit pas lever
    parser.update_stats("not a dict", {}, 0)


# ---------------------------------------------------------------------------
# INTÉGRATION COMPLÈTE
# ---------------------------------------------------------------------------


def test_full_response_parsing():
    """Test bout-en-bout avec une réponse complète."""
    res = {
        "message": {
            "content": "<|im_start|>Hello<|im_end|>",
            "tool_calls": [
                {
                    "function": {
                        "name": "read_file",
                        "arguments": {"path": "x.py"},
                    }
                }
            ],
        },
        "prompt_eval_count": 10,
        "eval_count": 5,
        "context_window": 4096,
    }

    parser = OllamaResponseParser()

    text = parser.parse_text(res)
    calls = parser.parse_tool_calls(res)
    stats = {}
    parser.update_stats(stats, res, 0)

    assert text == "Hello"
    assert len(calls) == 1
    assert calls[0].name == "read_file"
    assert stats["total_tokens"] == 15
