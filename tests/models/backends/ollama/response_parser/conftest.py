# tests/models/backends/ollama/response_parser/conftest.py

from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# FIXTURES — RÉPONSES OLLAMA
# ---------------------------------------------------------------------------


@pytest.fixture
def ollama_simple_response() -> dict:
    """Format Ollama natif simple."""
    return {"message": {"content": "hello"}}


@pytest.fixture
def ollama_response_with_special_tokens() -> dict:
    """Format Ollama avec special tokens dans le contenu."""
    return {
        "message": {
            "content": "<|im_start|>hello<|im_end|>"
        }
    }


@pytest.fixture
def openai_choices_response() -> dict:
    """Format OpenAI-compatible."""
    return {
        "choices": [
            {"message": {"content": "world"}}
        ]
    }


@pytest.fixture
def ollama_tool_call_response() -> dict:
    """Format Ollama avec tool_call."""
    return {
        "message": {
            "content": "",
            "tool_calls": [
                {
                    "function": {
                        "name": "read_file",
                        "arguments": {"path": "x.py"},
                    }
                }
            ],
        }
    }


@pytest.fixture
def openai_tool_call_response() -> dict:
    """Format OpenAI avec tool_call."""
    return {
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {
                            "function": {
                                "name": "write_file",
                                "arguments": {"path": "y.py", "content": "x"},
                            }
                        }
                    ]
                }
            }
        ]
    }


@pytest.fixture
def ollama_stats_response() -> dict:
    """Format Ollama avec statistiques."""
    return {
        "message": {"content": "hi"},
        "prompt_eval_count": 10,
        "eval_count": 5,
        "context_window": 4096,
    }


@pytest.fixture
def openai_stats_response() -> dict:
    """Format OpenAI avec statistiques."""
    return {
        "choices": [{"message": {"content": "hi"}}],
        "prompt_tokens": 20,
        "completion_tokens": 8,
        "context_length": 8192,
    }
