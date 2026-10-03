# tests/models/backends/ollama/response_parser/test_constants.py

from __future__ import annotations

from forgecode.models.backends.ollama.response_parser.constants import (
    COMPLETION_TOKEN_KEYS,
    CONTEXT_WINDOW_KEYS,
    PROMPT_TOKEN_KEYS,
    SPECIAL_TOKENS,
)


def test_special_tokens_is_tuple():
    assert isinstance(SPECIAL_TOKENS, tuple)


def test_special_tokens_contains_im_end():
    assert "<|im_end|>" in SPECIAL_TOKENS


def test_special_tokens_contains_im_start():
    assert "<|im_start|>" in SPECIAL_TOKENS


def test_prompt_token_keys_order():
    # prompt_eval_count doit être prioritaire
    assert PROMPT_TOKEN_KEYS[0] == "prompt_eval_count"
    assert "prompt_tokens" in PROMPT_TOKEN_KEYS


def test_completion_token_keys_order():
    assert COMPLETION_TOKEN_KEYS[0] == "eval_count"
    assert "completion_tokens" in COMPLETION_TOKEN_KEYS


def test_context_window_keys_order():
    assert CONTEXT_WINDOW_KEYS[0] == "context_window"
    assert "context_length" in CONTEXT_WINDOW_KEYS
    assert "num_ctx" in CONTEXT_WINDOW_KEYS
