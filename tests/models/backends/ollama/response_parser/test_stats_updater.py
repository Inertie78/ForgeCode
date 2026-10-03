# tests/models/backends/ollama/response_parser/test_stats_updater.py

from __future__ import annotations

from forgecode.models.backends.ollama.response_parser.stats_updater import (
    update_stats,
)


# ---------------------------------------------------------------------------
# CAS LIMITES
# ---------------------------------------------------------------------------


def test_stats_not_a_dict_no_op():
    update_stats("not a dict", {}, 0)
    # Pas d'erreur


def test_res_not_a_dict_uses_empty():
    stats = {}
    update_stats(stats, None, 4096)

    assert stats["prompt_tokens"] == 0
    assert stats["completion_tokens"] == 0
    assert stats["context_window"] == 4096


def test_empty_res():
    stats = {}
    update_stats(stats, {}, 2048)

    assert stats["prompt_tokens"] == 0
    assert stats["completion_tokens"] == 0
    assert stats["total_tokens"] == 0
    assert stats["context_window"] == 2048


# ---------------------------------------------------------------------------
# FORMAT OLLAMA
# ---------------------------------------------------------------------------


def test_ollama_stats(ollama_stats_response):
    stats = {}
    update_stats(stats, ollama_stats_response, 0)

    assert stats["prompt_tokens"] == 10
    assert stats["completion_tokens"] == 5
    assert stats["total_tokens"] == 15
    assert stats["context_window"] == 4096


# ---------------------------------------------------------------------------
# FORMAT OPENAI
# ---------------------------------------------------------------------------


def test_openai_stats(openai_stats_response):
    stats = {}
    update_stats(stats, openai_stats_response, 0)

    assert stats["prompt_tokens"] == 20
    assert stats["completion_tokens"] == 8
    assert stats["total_tokens"] == 28
    assert stats["context_window"] == 8192


# ---------------------------------------------------------------------------
# PRIORITÉS
# ---------------------------------------------------------------------------


def test_ollama_keys_priority():
    """prompt_eval_count a priorité sur prompt_tokens."""
    res = {
        "prompt_eval_count": 100,
        "prompt_tokens": 999,
    }
    stats = {}
    update_stats(stats, res, 0)

    assert stats["prompt_tokens"] == 100


def test_eval_count_priority():
    res = {
        "eval_count": 50,
        "completion_tokens": 999,
    }
    stats = {}
    update_stats(stats, res, 0)

    assert stats["completion_tokens"] == 50


def test_context_window_priority():
    res = {
        "context_window": 111,
        "context_length": 222,
        "num_ctx": 333,
    }
    stats = {}
    update_stats(stats, res, 0)

    assert stats["context_window"] == 111


def test_context_length_fallback():
    res = {"context_length": 222}
    stats = {}
    update_stats(stats, res, 0)

    assert stats["context_window"] == 222


def test_num_ctx_fallback():
    res = {"num_ctx": 333}
    stats = {}
    update_stats(stats, res, 0)

    assert stats["context_window"] == 333


# ---------------------------------------------------------------------------
# TYPES INVALIDES
# ---------------------------------------------------------------------------


def test_invalid_prompt_tokens_becomes_zero():
    res = {"prompt_eval_count": "not a number"}
    stats = {}
    update_stats(stats, res, 0)

    assert stats["prompt_tokens"] == 0


def test_invalid_completion_tokens_becomes_zero():
    res = {"eval_count": "invalid"}
    stats = {}
    update_stats(stats, res, 0)

    assert stats["completion_tokens"] == 0


def test_invalid_context_window_becomes_zero():
    res = {"context_window": "not a number"}
    stats = {}
    update_stats(stats, res, 0)

    assert stats["context_window"] == 0


def test_string_int_is_coerced():
    """Les strings numériques sont converties."""
    res = {
        "prompt_eval_count": "42",
        "eval_count": "10",
    }
    stats = {}
    update_stats(stats, res, 0)

    assert stats["prompt_tokens"] == 42
    assert stats["completion_tokens"] == 10


def test_none_becomes_zero():
    res = {
        "prompt_eval_count": None,
        "eval_count": None,
    }
    stats = {}
    update_stats(stats, res, 0)

    assert stats["prompt_tokens"] == 0
    assert stats["completion_tokens"] == 0
