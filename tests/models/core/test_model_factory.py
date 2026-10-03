# tests/models/core/test_model_factory.py

"""
Tests de la priorité de configuration :
    models.json (extra) > settings.json

Couvre :
    - n_gpu_layers lu depuis extra
    - n_threads lu depuis extra
    - n_batch lu depuis extra
    - fallback settings.json si extra absent
    - comportement identique pour ollama (champs ignorés)
"""

from __future__ import annotations

import pytest

from forgecode.models.core.model_factory import build_models


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _make_data(extra: dict) -> dict:
    return {
        "models": [
            {
                "name": "test_model",
                "backend": "llama_cpp",
                "model_name": "test",
                "role": "general",
                "tier": "core",
                "temperature": 0.2,
                "max_tokens": 512,
                "extra": extra,
            }
        ]
    }


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------


def test_n_gpu_layers_read_from_extra():
    """n_gpu_layers défini dans extra est propagé dans LLMConfig."""
    mm = build_models(_make_data({"n_gpu_layers": 0}))
    entry = mm.registry.get_entry("test_model")

    assert entry["config"].n_gpu_layers == 0


def test_n_threads_read_from_extra():
    """n_threads défini dans extra est propagé dans LLMConfig."""
    mm = build_models(_make_data({"n_threads": 12}))
    entry = mm.registry.get_entry("test_model")

    assert entry["config"].n_threads == 12


def test_n_batch_read_from_extra():
    """n_batch défini dans extra est propagé dans LLMConfig."""
    mm = build_models(_make_data({"n_batch": 512}))
    entry = mm.registry.get_entry("test_model")

    assert entry["config"].n_batch == 512


def test_extra_absent_gives_none():
    """Sans extra, les champs llama.cpp sont None (fallback settings.json)."""
    mm = build_models(_make_data({}))
    entry = mm.registry.get_entry("test_model")

    assert entry["config"].n_gpu_layers is None
    assert entry["config"].n_threads is None
    assert entry["config"].n_batch is None


def test_extra_non_dict_is_ignored():
    """Un extra non-dict ne casse pas le build."""
    mm = build_models(_make_data("not a dict"))  # type: ignore[arg-type]
    entry = mm.registry.get_entry("test_model")

    assert entry["config"].n_gpu_layers is None
    assert entry["config"].extra == {}


def test_response_format_still_read_from_extra():
    """response_format continue de fonctionner comme avant."""
    mm = build_models(_make_data({"response_format": "json"}))
    entry = mm.registry.get_entry("test_model")

    assert entry["config"].response_format == "json"


def test_extra_is_preserved():
    """Le dict extra est conservé tel quel dans LLMConfig."""
    extra = {"n_gpu_layers": 20, "custom_key": "custom_value"}
    mm = build_models(_make_data(extra))
    entry = mm.registry.get_entry("test_model")

    assert entry["config"].extra["custom_key"] == "custom_value"
