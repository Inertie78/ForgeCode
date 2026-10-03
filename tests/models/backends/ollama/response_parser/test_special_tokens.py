# tests/models/backends/ollama/response_parser/test_special_tokens.py

from __future__ import annotations

from forgecode.models.backends.ollama.response_parser.special_tokens import (
    clean_special_tokens,
)


# ---------------------------------------------------------------------------
# CAS LIMITES
# ---------------------------------------------------------------------------


def test_none_returns_empty():
    assert clean_special_tokens(None) == ""


def test_int_returns_empty():
    assert clean_special_tokens(42) == ""


def test_list_returns_empty():
    assert clean_special_tokens(["a", "b"]) == ""


def test_empty_string():
    assert clean_special_tokens("") == ""


# ---------------------------------------------------------------------------
# NORMALISATION
# ---------------------------------------------------------------------------


def test_plain_text_unchanged():
    assert clean_special_tokens("hello world") == "hello world"


def test_remove_im_start():
    assert clean_special_tokens("<|im_start|>hello") == "hello"


def test_remove_im_end():
    assert clean_special_tokens("hello<|im_end|>") == "hello"


def test_remove_multiple_tokens():
    text = "<|im_start|><|assistant|>hello<|im_end|>"
    assert clean_special_tokens(text) == "hello"


def test_remove_all_known_tokens():
    text = (
        "<|endoftext|><|eot_id|>"
        "<|start_header_id|><|end_header_id|>"
        "<|user|><|system|>"
        "real content"
    )
    assert clean_special_tokens(text) == "real content"


def test_preserves_inner_content():
    text = "<|im_start|>line1\nline2<|im_end|>"
    assert clean_special_tokens(text) == "line1\nline2"
