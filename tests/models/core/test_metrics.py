# tests/models/core/test_metrics.py

"""
Tests des métriques d'appel LLM.

Couvre :
    - CallMetrics (dataclass frozen)
    - MetricsCollector (chrono, tokens, VRAM, RAM)
    - VramSampler (thread, nvidia-smi, psutil)
    - Intégration avec BaseLLM (get_metrics, set_metrics)
    - Instrumentation llama.cpp stream (TTFT)

Style : pytest pur, pas de unittest.TestCase.
"""

from __future__ import annotations

import time
from typing import AsyncIterator
from unittest.mock import patch

import pytest

from forgecode.models.core.base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
    LLMConfig,
)
from forgecode.models.core.metrics import CallMetrics, MetricsCollector
from forgecode.models.core.vram_sampler import (
    SamplerSnapshot,
    VramSampler,
    _read_process_ram_mb,
    _read_vram_used_mb,
)


# ---------------------------------------------------------------------------
# FIXTURES / HELPERS
# ---------------------------------------------------------------------------


class DummyLLM(BaseLLM):
    """LLM minimal pour tester BaseLLM.get_metrics()."""

    async def complete(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        return CompletionResponse(text="ok", tool_calls=[], raw=None)

    async def stream_completion(
        self, request: CompletionRequest
    ) -> AsyncIterator[str]:
        yield "ok"

    async def embed(
        self, request: EmbeddingsRequest
    ) -> EmbeddingsResponse:
        return EmbeddingsResponse(
            embeddings=[[0.0] for _ in request.texts],
            raw=None,
        )


# ---------------------------------------------------------------------------
# CallMetrics
# ---------------------------------------------------------------------------


def test_call_metrics_empty():
    """CallMetrics.empty() retourne un objet avec toutes valeurs neutres."""
    m = CallMetrics.empty()

    assert m.latency_s == 0.0
    assert m.ttft_s == 0.0
    assert m.prompt_tokens == 0
    assert m.completion_tokens == 0
    assert m.total_tokens == 0
    assert m.tokens_per_s == 0.0
    assert m.vram_delta_mb == 0
    assert m.ram_delta_mb == 0


def test_call_metrics_frozen():
    """CallMetrics est immutable (frozen=True)."""
    m = CallMetrics.empty()

    with pytest.raises(Exception):
        m.latency_s = 1.0  # type: ignore[misc]


def test_call_metrics_to_dict():
    """to_dict() retourne un dict avec toutes les clés."""
    m = CallMetrics(
        latency_s=1.5,
        ttft_s=0.3,
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150,
        tokens_per_s=33.333,
        vram_baseline_mb=2000,
        vram_peak_mb=9000,
        vram_delta_mb=7000,
        ram_baseline_mb=500,
        ram_peak_mb=600,
        ram_delta_mb=100,
    )

    d = m.to_dict()

    assert d["latency_s"] == 1.5
    assert d["ttft_s"] == 0.3
    assert d["prompt_tokens"] == 100
    assert d["completion_tokens"] == 50
    assert d["total_tokens"] == 150
    assert d["tokens_per_s"] == 33.333
    assert d["vram_delta_mb"] == 7000
    assert d["ram_delta_mb"] == 100


# ---------------------------------------------------------------------------
# MetricsCollector
# ---------------------------------------------------------------------------


def test_collector_start_finish_latency_positive():
    """start() puis finish() → latency_s > 0."""
    c = MetricsCollector()
    c.start()
    time.sleep(0.01)
    m = c.finish()

    assert m.latency_s > 0.0
    assert m.ttft_s == 0.0


def test_collector_first_token_idempotent():
    """mark_first_token() ne retient que le premier marquage."""
    c = MetricsCollector()
    c.start()

    c.mark_first_token()
    first = c._first_token_time

    time.sleep(0.005)
    c.mark_first_token()
    second = c._first_token_time

    assert first == second


def test_collector_tokens_and_tps():
    """record_* + finish() → total_tokens et tokens_per_s cohérents."""
    c = MetricsCollector()
    c.start()
    c.record_prompt_tokens(100)
    c.record_completion_tokens(50)
    time.sleep(0.05)
    m = c.finish()

    assert m.prompt_tokens == 100
    assert m.completion_tokens == 50
    assert m.total_tokens == 150
    assert m.tokens_per_s > 0.0


def test_collector_no_start_latency_zero():
    """Sans start(), finish() retourne latency_s = 0.0 (safe)."""
    c = MetricsCollector()
    c.record_prompt_tokens(10)
    c.record_completion_tokens(5)
    m = c.finish()

    assert m.latency_s == 0.0
    assert m.ttft_s == 0.0
    assert m.tokens_per_s == 0.0
    assert m.total_tokens == 15


def test_collector_vram_ram_snapshot():
    """set_vram / set_ram → deltas cohérents."""
    c = MetricsCollector()
    c.set_vram(baseline_mb=2000, peak_mb=9000)
    c.set_ram(baseline_mb=500, peak_mb=600)
    m = c.finish()

    assert m.vram_baseline_mb == 2000
    assert m.vram_peak_mb == 9000
    assert m.vram_delta_mb == 7000
    assert m.ram_baseline_mb == 500
    assert m.ram_peak_mb == 600
    assert m.ram_delta_mb == 100


def test_collector_peak_never_below_baseline():
    """Si peak < baseline, on clampe peak à baseline."""
    c = MetricsCollector()
    c.set_vram(baseline_mb=5000, peak_mb=1000)
    c.set_ram(baseline_mb=800, peak_mb=100)
    m = c.finish()

    assert m.vram_peak_mb == 5000
    assert m.vram_delta_mb == 0
    assert m.ram_peak_mb == 800
    assert m.ram_delta_mb == 0


def test_collector_negative_values_clamped():
    """Les valeurs négatives sont ramenées à 0."""
    c = MetricsCollector()
    c.record_prompt_tokens(-5)
    c.record_completion_tokens(-10)
    c.set_vram(baseline_mb=-100, peak_mb=-50)
    m = c.finish()

    assert m.prompt_tokens == 0
    assert m.completion_tokens == 0
    assert m.vram_baseline_mb == 0
    assert m.vram_peak_mb == 0


# ---------------------------------------------------------------------------
# VramSampler — helpers bas niveau
# ---------------------------------------------------------------------------


def test_read_process_ram_mb_returns_int_or_none():
    """_read_process_ram_mb retourne un int > 0 (psutil installé)."""
    val = _read_process_ram_mb()
    assert val is None or (isinstance(val, int) and val > 0)


def test_read_vram_used_mb_returns_int_or_none():
    """_read_vram_used_mb retourne un int >= 0 ou None."""
    val = _read_vram_used_mb()
    assert val is None or (isinstance(val, int) and val >= 0)


# ---------------------------------------------------------------------------
# VramSampler — lifecycle
# ---------------------------------------------------------------------------


def test_sampler_invalid_interval():
    """Interval <= 0 → ValueError."""
    with pytest.raises(ValueError):
        VramSampler(interval_s=0)


def test_sampler_start_stop_returns_snapshot():
    """start() puis stop() → SamplerSnapshot."""
    sampler = VramSampler(interval_s=0.05)
    sampler.start()
    time.sleep(0.15)
    snap = sampler.stop()

    assert isinstance(snap, SamplerSnapshot)
    assert snap.vram_baseline_mb >= 0
    assert snap.vram_peak_mb >= snap.vram_baseline_mb
    assert snap.ram_baseline_mb >= 0
    assert snap.ram_peak_mb >= snap.ram_baseline_mb


def test_sampler_start_idempotent():
    """start() deux fois → pas de second thread."""
    sampler = VramSampler(interval_s=0.05)
    sampler.start()
    thread1 = sampler._thread
    sampler.start()
    thread2 = sampler._thread
    sampler.stop()

    assert thread1 is thread2


def test_sampler_stop_idempotent():
    """stop() deux fois → pas d'exception."""
    sampler = VramSampler(interval_s=0.05)
    sampler.start()
    snap1 = sampler.stop()
    snap2 = sampler.stop()

    assert isinstance(snap1, SamplerSnapshot)
    assert isinstance(snap2, SamplerSnapshot)


def test_sampler_context_manager():
    """with VramSampler() → start/stop automatiques."""
    with VramSampler(interval_s=0.05) as sampler:
        time.sleep(0.1)

    # Après sortie du with, le thread est arrêté
    assert sampler._thread is None


def test_sampler_snapshot_to_dict():
    """SamplerSnapshot.to_dict() retourne les 4 clés."""
    snap = SamplerSnapshot(
        vram_baseline_mb=100,
        vram_peak_mb=200,
        ram_baseline_mb=300,
        ram_peak_mb=400,
    )
    d = snap.to_dict()

    assert d == {
        "vram_baseline_mb": 100,
        "vram_peak_mb": 200,
        "ram_baseline_mb": 300,
        "ram_peak_mb": 400,
    }


def test_sampler_handles_missing_nvml():
    """Sans NVML (pynvml absent/échoué), la VRAM reste à 0, la RAM continue."""
    from forgecode.models.core import vram_sampler as vs

    with patch.object(vs, "_nvml_available", False), \
         patch.object(vs, "_nvml_handle", None), \
         patch.object(vs, "_pynvml", None):
        sampler = vs.VramSampler(interval_s=0.05)
        sampler.start()
        try:
            # Laisser au moins un tick
            import time
            time.sleep(0.1)
        finally:
            snapshot = sampler.stop()

    assert snapshot.vram_peak_mb == 0
    assert snapshot.vram_baseline_mb == 0
    # La RAM doit continuer à être mesurée (psutil présent)
    assert snapshot.ram_peak_mb >= 0


def test_sampler_reads_vram_via_nvml_when_available():
    """Quand NVML est dispo, _read_vram_used_mb renvoie une valeur >= 0."""
    from forgecode.models.core import vram_sampler as vs

    if not vs._nvml_available:
        import pytest
        pytest.skip("NVML non disponible sur cette machine")

    val = vs._read_vram_used_mb()
    assert val is None or val >= 0


# ---------------------------------------------------------------------------
# BaseLLM — get_metrics / set_metrics
# ---------------------------------------------------------------------------


def test_base_llm_metrics_none_by_default():
    """Un LLM neuf n'a pas de métriques."""
    cfg = LLMConfig(model_name="dummy")
    llm = DummyLLM(cfg)

    assert llm.get_metrics() is None
    assert llm.metrics_to_dict() is None


def test_base_llm_set_and_get_metrics():
    """set_metrics() puis get_metrics() retourne le même objet."""
    cfg = LLMConfig(model_name="dummy")
    llm = DummyLLM(cfg)

    m = CallMetrics(latency_s=1.0, prompt_tokens=10)
    llm.set_metrics(m)

    assert llm.get_metrics() is m

    d = llm.metrics_to_dict()
    assert d is not None
    assert d["latency_s"] == 1.0


def test_base_llm_clear_metrics():
    """clear_metrics() remet à None."""
    cfg = LLMConfig(model_name="dummy")
    llm = DummyLLM(cfg)

    llm.set_metrics(CallMetrics(latency_s=1.0))
    llm.clear_metrics()

    assert llm.get_metrics() is None


# ---------------------------------------------------------------------------
# Intégration — llama.cpp stream (TTFT)
# ---------------------------------------------------------------------------


def test_llama_cpp_caller_stream_sets_ttft_and_latency():
    """
    Vérifie que LlamaCppCaller.run_stream() alimente last_metrics
    avec ttft_s > 0 et latency_s > ttft_s.

    Utilise un générateur factice qui yield 3 chunks avec un
    délai entre chaque, sans dépendre de llama_cpp.
    """
    from forgecode.models.backends.llama_cpp.call_adapter import LlamaCppCaller

    caller = LlamaCppCaller()

    def _slow_gen():
        time.sleep(0.05)
        yield "a"
        time.sleep(0.05)
        yield "b"
        time.sleep(0.05)
        yield "c"

    async def _consume():
        chunks = []
        async for c in caller.run_stream(_slow_gen):
            chunks.append(c)
        return chunks

    import asyncio
    chunks = asyncio.run(_consume())

    assert chunks == ["a", "b", "c"]
    assert caller.last_metrics is not None
    assert caller.last_metrics.latency_s > 0.0
    assert caller.last_metrics.ttft_s > 0.0
    assert caller.last_metrics.ttft_s < caller.last_metrics.latency_s
