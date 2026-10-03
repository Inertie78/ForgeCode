# tests/models/backends/ollama/response_parser/test_tool_call_parser.py

from __future__ import annotations

from forgecode.models.core.base import ToolCall
from forgecode.models.backends.ollama.response_parser.tool_call_parser import (
    parse_tool_calls,
)


# ---------------------------------------------------------------------------
# CAS LIMITES
# ---------------------------------------------------------------------------


def test_none_returns_empty():
    assert parse_tool_calls(None) == []


def test_string_returns_empty():
    assert parse_tool_calls("not a dict") == []


def test_empty_dict_returns_empty():
    assert parse_tool_calls({}) == []


def test_list_returns_empty():
    assert parse_tool_calls([1, 2, 3]) == []


# ---------------------------------------------------------------------------
# FORMAT OLLAMA
# ---------------------------------------------------------------------------


def test_ollama_tool_call(ollama_tool_call_response):
    calls = parse_tool_calls(ollama_tool_call_response)

    assert len(calls) == 1
    assert isinstance(calls[0], ToolCall)
    assert calls[0].name == "read_file"
    assert calls[0].arguments == {"path": "x.py"}


def test_ollama_no_tool_calls_key():
    res = {"message": {"content": "hi"}}
    assert parse_tool_calls(res) == []


def test_ollama_empty_tool_calls():
    res = {"message": {"content": "hi", "tool_calls": []}}
    assert parse_tool_calls(res) == []


def test_ollama_tool_call_without_function_wrapper():
    """Format alternatif : {"name": ..., "arguments": ...} sans 'function'."""
    res = {
        "message": {
            "tool_calls": [
                {"name": "read_file", "arguments": {"path": "x.py"}}
            ]
        }
    }
    calls = parse_tool_calls(res)

    assert len(calls) == 1
    assert calls[0].name == "read_file"
    assert calls[0].arguments == {"path": "x.py"}


# ---------------------------------------------------------------------------
# FORMAT OPENAI
# ---------------------------------------------------------------------------


def test_openai_tool_call(openai_tool_call_response):
    calls = parse_tool_calls(openai_tool_call_response)

    assert len(calls) == 1
    assert calls[0].name == "write_file"
    assert calls[0].arguments == {"path": "y.py", "content": "x"}


def test_openai_empty_choices():
    res = {"choices": []}
    assert parse_tool_calls(res) == []


# ---------------------------------------------------------------------------
# CAS MALFORMÉS
# ---------------------------------------------------------------------------


def test_tool_call_not_a_dict():
    res = {"message": {"tool_calls": ["not a dict", 42]}}
    assert parse_tool_calls(res) == []


def test_function_not_a_dict():
    """Si 'function' n'est pas un dict, on tombe sur name/arguments."""
    res = {
        "message": {
            "tool_calls": [
                {"function": "invalid", "name": "fallback", "arguments": {"x": 1}}
            ]
        }
    }
    calls = parse_tool_calls(res)

    assert len(calls) == 1
    assert calls[0].name == "fallback"


def test_arguments_none_becomes_empty_dict():
    res = {
        "message": {
            "tool_calls": [
                {"name": "read_file", "arguments": None}
            ]
        }
    }
    calls = parse_tool_calls(res)

    assert len(calls) == 1
    assert calls[0].arguments == {}


def test_arguments_not_a_dict_becomes_empty():
    res = {
        "message": {
            "tool_calls": [
                {"name": "read_file", "arguments": "not a dict"}
            ]
        }
    }
    calls = parse_tool_calls(res)

    assert len(calls) == 1
    assert calls[0].arguments == {}


def test_name_not_a_string_becomes_empty():
    res = {
        "message": {
            "tool_calls": [
                {"name": 42, "arguments": {"x": 1}}
            ]
        }
    }
    calls = parse_tool_calls(res)

    assert len(calls) == 1
    assert calls[0].name == ""


def test_multiple_tool_calls():
    res = {
        "message": {
            "tool_calls": [
                {"function": {"name": "tool_a", "arguments": {"x": 1}}},
                {"function": {"name": "tool_b", "arguments": {"y": 2}}},
            ]
        }
    }
    calls = parse_tool_calls(res)

    assert len(calls) == 2
    assert calls[0].name == "tool_a"
    assert calls[1].name == "tool_b"
