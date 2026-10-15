# tests/benchmarks/ranking/test_canonical.py
"""Tests pour canonical_id et la jointure (canonical_id, backend, device)."""

from forgecode.benchmarks.ranking.loader import (
    _derive_canonical,
    merge_cells,
)
from forgecode.benchmarks.ranking.ranker import RankedCell


def test_derive_canonical_strips_backend_suffix():
    assert _derive_canonical("llama3.1-8b-q4km-ollama") == "llama3.1-8b-q4km"
    assert _derive_canonical("llama3.1-8b-q4km-llamacpp-gpu") == "llama3.1-8b-q4km"
    assert _derive_canonical("llama3.1-8b-q4km-llamacpp-cpu") == "llama3.1-8b-q4km"
    assert _derive_canonical("qwen2.5-coder-7b-ollama") == "qwen2.5-coder-7b"


def test_derive_canonical_no_suffix():
    assert _derive_canonical("plain-model") == "plain-model"


def test_merge_cells_joins_on_canonical_backend_device():
    a = RankedCell(
        spec_id="llama3.1-8b-q4km-ollama",
        canonical_id="llama3.1-8b-q4km",
        backend="ollama",
        device="auto",
        score_agentic=0.9,
    )
    s = RankedCell(
        spec_id="llama3.1-8b-q4km-ollama",
        canonical_id="llama3.1-8b-q4km",
        backend="ollama",
        device="auto",
        score_simple=0.85,
    )
    merged = merge_cells([a], [s])
    assert len(merged) == 1
    assert merged[0].score_agentic == 0.9
    assert merged[0].score_simple == 0.85


def test_merge_cells_distinguishes_device():
    """gpu et cpu ne doivent PAS être fusionnés."""
    gpu = RankedCell(
        spec_id="m-llamacpp-gpu",
        canonical_id="m",
        backend="llama_cpp",
        device="gpu",
        score_agentic=0.9,
    )
    cpu = RankedCell(
        spec_id="m-llamacpp-cpu",
        canonical_id="m",
        backend="llama_cpp",
        device="cpu",
        score_agentic=0.8,
    )
    merged = merge_cells([gpu, cpu], [])
    assert len(merged) == 2
    assert {c.device for c in merged} == {"gpu", "cpu"}


def test_merge_cells_fallback_to_spec_id_when_no_canonical():
    """Sans canonical_id, on retombe sur spec_id."""
    a = RankedCell(spec_id="x", backend="ollama", device="auto", score_agentic=0.5)
    s = RankedCell(spec_id="x", backend="ollama", device="auto", score_simple=0.4)
    merged = merge_cells([a], [s])
    assert len(merged) == 1
    assert merged[0].score_simple == 0.4
