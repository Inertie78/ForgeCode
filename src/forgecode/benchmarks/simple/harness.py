# benchmarks/harness.py

"""
Harnais de benchmark : orchestre les appels LLM sur les tâches
et collecte les métriques.

Responsabilités :
    - charger les tâches (benchmarks.tasks)
    - charger les modèles (OllamaLLM, LlamaCppLLM) avec override
    - exécuter N runs + warmup par cellule
    - collecter les métriques (latency, TTFT, tokens, VRAM, RAM)
    - scorer chaque réponse
    - retourner une liste de RunResult

Ne fait pas :
    - le rendu markdown (voir report.py)
    - le CLI (voir run.py)

Design :
    - chaque cellule = (backend, n_gpu_layers, task)
    - warmup jeté, puis N runs mesurés
    - une erreur sur un run ne casse pas le benchmark
    - métriques extraites de BaseLLM.get_metrics()
"""

from __future__ import annotations

import asyncio
import statistics
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from forgecode.models.core import (
    BaseLLM,
    CallMetrics,
    CompletionRequest,
    LLMConfig,
)
from forgecode.benchmarks.simple.scorer import ScoreResult, score as score_response
from forgecode.benchmarks.simple.tasks import load_task, load_tasks


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_RUNS = 5
DEFAULT_WARMUP = 1
DEFAULT_THRESHOLD = 0.7

# Modèles communs aux deux backends (même modèle, même quantization)
OLLAMA_MODEL_NAME = "llama3.1:8b"
LLAMA_CPP_MODEL_PATH = (
    "/home/inertie/models/gguf/Llama-3.1-8B-Instruct-Q4_K_M.gguf"
)

# Variantes n_gpu_layers pour llama.cpp
LLAMA_CPP_GPU_VARIANTS: list[int] = [0, 20, -1]


# ---------------------------------------------------------------------------
# RÉSULTATS
# ---------------------------------------------------------------------------


@dataclass
class RunResult:
    """Résultat d'un run unique."""

    backend: str
    n_gpu_layers: Optional[int]
    task_id: str
    run_index: int

    response_text: str = ""
    metrics: Optional[CallMetrics] = None
    score: Optional[ScoreResult] = None
    error: Optional[str] = None
    wall_time_s: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "backend": self.backend,
            "n_gpu_layers": self.n_gpu_layers,
            "task_id": self.task_id,
            "run_index": self.run_index,
            "wall_time_s": self.wall_time_s,
            "metrics": self.metrics.to_dict() if self.metrics else None,
            "score": self.score.to_dict() if self.score else None,
            "error": self.error,
        }


@dataclass
class CellSummary:
    """Résumé statistique d'une cellule (backend, n_gpu_layers, task)."""

    backend: str
    n_gpu_layers: Optional[int]
    task_id: str

    runs: list[RunResult] = field(default_factory=list)

    # Stats agrégées (calculées dans .finalize())
    n_runs: int = 0
    n_errors: int = 0
    latency_mean_s: float = 0.0
    latency_stdev_s: float = 0.0
    ttft_mean_s: float = 0.0
    tokens_per_s_mean: float = 0.0
    vram_peak_mean_mb: float = 0.0
    ram_peak_mean_mb: float = 0.0
    score_mean: float = 0.0
    score_stdev: float = 0.0
    pass_rate: float = 0.0

    def finalize(self) -> None:
        """Calcule les stats agrégées à partir des runs."""
        self.n_runs = len(self.runs)
        self.n_errors = sum(1 for r in self.runs if r.error)

        valid = [
            r for r in self.runs
            if r.error is None and r.metrics is not None and r.score is not None
        ]

        if not valid:
            return

        latencies = [r.metrics.latency_s for r in valid if r.metrics]
        ttfts = [r.metrics.ttft_s for r in valid if r.metrics]
        tps = [r.metrics.tokens_per_s for r in valid if r.metrics]
        vram = [r.metrics.vram_peak_mb for r in valid if r.metrics]
        ram = [r.metrics.ram_peak_mb for r in valid if r.metrics]
        scores = [r.score.score for r in valid if r.score]

        self.latency_mean_s = statistics.mean(latencies) if latencies else 0.0
        self.latency_stdev_s = statistics.stdev(latencies) if len(latencies) > 1 else 0.0
        self.ttft_mean_s = statistics.mean(ttfts) if ttfts else 0.0
        self.tokens_per_s_mean = statistics.mean(tps) if tps else 0.0
        self.vram_peak_mean_mb = statistics.mean(vram) if vram else 0.0
        self.ram_peak_mean_mb = statistics.mean(ram) if ram else 0.0
        self.score_mean = statistics.mean(scores) if scores else 0.0
        self.score_stdev = statistics.stdev(scores) if len(scores) > 1 else 0.0
        self.pass_rate = (
            sum(1 for r in valid if r.score and r.score.passed) / len(valid)
            if valid else 0.0
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "backend": self.backend,
            "n_gpu_layers": self.n_gpu_layers,
            "task_id": self.task_id,
            "n_runs": self.n_runs,
            "n_errors": self.n_errors,
            "latency_mean_s": round(self.latency_mean_s, 3),
            "latency_stdev_s": round(self.latency_stdev_s, 3),
            "ttft_mean_s": round(self.ttft_mean_s, 3),
            "tokens_per_s_mean": round(self.tokens_per_s_mean, 2),
            "vram_peak_mean_mb": round(self.vram_peak_mean_mb, 1),
            "ram_peak_mean_mb": round(self.ram_peak_mean_mb, 1),
            "score_mean": round(self.score_mean, 3),
            "score_stdev": round(self.score_stdev, 3),
            "pass_rate": round(self.pass_rate, 3),
        }


# ---------------------------------------------------------------------------
# CHARGEMENT DES MODÈLES
# ---------------------------------------------------------------------------


def _build_ollama_llm() -> BaseLLM:
    """Instancie OllamaLLM pour llama3.1:8b."""
    from forgecode.models.backends.ollama.ollama_model import OllamaLLM

    config = LLMConfig(
        model_name=OLLAMA_MODEL_NAME,
        temperature=0.0,
        max_tokens=512,
        api_url="http://localhost:11434",
    )
    return OllamaLLM(config)


def _build_llama_cpp_llm(n_gpu_layers: int) -> BaseLLM:
    """Instancie LlamaCppLLM pour le GGUF avec un n_gpu_layers donné."""
    from forgecode.models.backends.llama_cpp.llama_cpp_model import LlamaCppLLM

    config = LLMConfig(
        model_name="llama3.1-8b-gguf",
        temperature=0.0,
        max_tokens=512,
        n_threads=12,
        n_batch=512,
        n_gpu_layers=n_gpu_layers,
        extra={
            "model_path": LLAMA_CPP_MODEL_PATH,
            "n_ctx": 4096,
        },
    )
    return LlamaCppLLM(config)


# ---------------------------------------------------------------------------
# EXÉCUTION D'UN RUN
# ---------------------------------------------------------------------------


async def _run_once(
    llm: BaseLLM,
    task: dict[str, Any],
    backend: str,
    n_gpu_layers: Optional[int],
    run_index: int,
    threshold: float,
) -> RunResult:
    """
    Exécute un run unique et retourne un RunResult.

    Ne lève jamais d'exception : capture dans RunResult.error.
    """
    result = RunResult(
        backend=backend,
        n_gpu_layers=n_gpu_layers,
        task_id=task.get("id", "unknown"),
        run_index=run_index,
    )

    cfg_overrides = task.get("config", {})
    config = LLMConfig(
        model_name=llm.config.model_name,
        temperature=cfg_overrides.get("temperature", 0.0),
        max_tokens=cfg_overrides.get("max_tokens", 512),
        response_format=cfg_overrides.get("response_format"),
    )

    request = CompletionRequest(
        system_prompt=task.get("system_prompt"),
        messages=[{"role": "user", "content": task.get("user_prompt", "")}],
        config=config,
    )

    wall_start = time.perf_counter()
    try:
        response = await llm.complete(request)
        result.response_text = response.text
        result.metrics = llm.get_metrics()
        result.score = score_response(response.text, task, threshold=threshold)
    except Exception as exc:
        result.error = f"{type(exc).__name__}: {exc}"

    result.wall_time_s = time.perf_counter() - wall_start
    return result


# ---------------------------------------------------------------------------
# EXÉCUTION D'UNE CELLULE
# ---------------------------------------------------------------------------


async def _run_cell(
    llm: BaseLLM,
    task: dict[str, Any],
    backend: str,
    n_gpu_layers: Optional[int],
    runs: int,
    warmup: int,
    threshold: float,
) -> CellSummary:
    """
    Exécute une cellule (backend, n_gpu_layers, task).

    Warmup : runs jetés (chauffage du modèle).
    Runs : runs mesurés.
    """
    cell = CellSummary(
        backend=backend,
        n_gpu_layers=n_gpu_layers,
        task_id=task.get("id", "unknown"),
    )

    # Warmup (jeté)
    for i in range(warmup):
        await _run_once(llm, task, backend, n_gpu_layers, run_index=-1 - i, threshold=threshold)

    # Runs mesurés
    for i in range(runs):
        run = await _run_once(llm, task, backend, n_gpu_layers, run_index=i, threshold=threshold)
        cell.runs.append(run)

    cell.finalize()
    return cell


# ---------------------------------------------------------------------------
# ORCHESTRATION
# ---------------------------------------------------------------------------


async def run_benchmark(
    task_ids: Optional[list[str]] = None,
    runs: int = DEFAULT_RUNS,
    warmup: int = DEFAULT_WARMUP,
    threshold: float = DEFAULT_THRESHOLD,
    backends: Optional[list[str]] = None,
    gpu_variants: Optional[list[int]] = None,
) -> list[CellSummary]:
    """
    Lance le benchmark complet.

    Args:
        task_ids      : ids des tâches (None → toutes)
        runs          : nombre de runs mesurés par cellule
        warmup        : nombre de runs de warmup (jetés)
        threshold     : seuil de score pour "passed"
        backends      : ["ollama", "llama_cpp"] (None → les deux)
        gpu_variants  : variantes n_gpu_layers pour llama.cpp
                        (None → [0, 20, -1])

    Retourne une liste de CellSummary.
    """
    if task_ids is None:
        tasks = load_tasks()
    else:
        tasks = [load_task(tid) for tid in task_ids]

    if backends is None:
        backends = ["ollama", "llama_cpp"]

    if gpu_variants is None:
        gpu_variants = LLAMA_CPP_GPU_VARIANTS

    cells: list[CellSummary] = []

    # --- Ollama ---
    if "ollama" in backends:
        print("🔧 Loading Ollama model...")
        ollama_llm = _build_ollama_llm()

        for task in tasks:
            print(f"  📋 Ollama × {task['id']}")
            cell = await _run_cell(
                ollama_llm, task, "ollama", None,
                runs=runs, warmup=warmup, threshold=threshold,
            )
            cells.append(cell)

    # --- llama.cpp ---
    if "llama_cpp" in backends:
        for n_gpu_layers in gpu_variants:
            print(f"🔧 Loading llama.cpp model (n_gpu_layers={n_gpu_layers})...")
            try:
                llama_cpp_llm = _build_llama_cpp_llm(n_gpu_layers)
            except Exception as exc:
                print(f"  ❌ Failed to load llama.cpp: {exc}")
                continue

            for task in tasks:
                print(f"  📋 llama.cpp (gpu={n_gpu_layers}) × {task['id']}")
                cell = await _run_cell(
                    llama_cpp_llm, task, "llama_cpp", n_gpu_layers,
                    runs=runs, warmup=warmup, threshold=threshold,
                )
                cells.append(cell)

    return cells


def run_benchmark_sync(**kwargs: Any) -> list[CellSummary]:
    """Wrapper synchrone pour usage depuis un script."""
    return asyncio.run(run_benchmark(**kwargs))


__all__ = [
    "CellSummary",
    "RunResult",
    "run_benchmark",
    "run_benchmark_sync",
    "OLLAMA_MODEL_NAME",
    "LLAMA_CPP_MODEL_PATH",
    "LLAMA_CPP_GPU_VARIANTS",
]
