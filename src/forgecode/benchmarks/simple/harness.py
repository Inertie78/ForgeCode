# src/forgecode/benchmarks/simple/harness.py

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
    - canonical_id = identité modèle+quant, partagée entre backends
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
# IDENTITÉ CANONIQUE (pour jointure cross-benchmark)
# ---------------------------------------------------------------------------

# canonical_id : identité sémantique du modèle (modèle + quantization),
# indépendante du backend et du device. Doit correspondre à la valeur
# de canonical_id dans les specs agentic équivalentes.
CANONICAL_ID = "llama3.1-8b-q4km"

# spec_id stables, alignés sur le format agentic (suffixe backend).
# Le suffixe -gpu / -cpu est porté par le champ `device`, pas par spec_id.
OLLAMA_SPEC_ID = "llama3.1-8b-q4km-ollama"
LLAMA_CPP_SPEC_ID = "llama3.1-8b-q4km-llamacpp"


# ---------------------------------------------------------------------------
# HELPERS STATISTIQUES
# ---------------------------------------------------------------------------


def _extract_metric(valid: list["RunResult"], attr: str) -> list[float]:
    """Extrait une métrique depuis les runs valides."""
    return [
        getattr(r.metrics, attr)
        for r in valid
        if r.metrics is not None
    ]


def _mean_or_zero(values: list[float]) -> float:
    """Moyenne ou 0.0 si la liste est vide."""
    return statistics.mean(values) if values else 0.0


def _stdev_or_zero(values: list[float]) -> float:
    """Écart-type ou 0.0 si moins de 2 valeurs."""
    return statistics.stdev(values) if len(values) > 1 else 0.0


def _device_from_gpu_layers(n_gpu_layers: Optional[int]) -> str:
    """
    Traduit n_gpu_layers en label de device normalisé.

    - None (Ollama) → "auto"
    - 0             → "cpu"
    - -1            → "gpu"
    - > 0           → "gpu" (offload partiel, traité comme gpu)
    """
    if n_gpu_layers is None:
        return "auto"
    if n_gpu_layers == 0:
        return "cpu"
    return "gpu"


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
    """
    Résumé statistique d'une cellule (backend, n_gpu_layers, task).

    Porte l'identité canonique (spec_id, canonical_id, model_name,
    device) pour permettre la jointure cross-benchmark avec l'agentic.
    """

    # Identité de la cellule
    backend: str
    n_gpu_layers: Optional[int]
    task_id: str

    # Identité canonique (pour jointure cross-benchmark)
    spec_id: str = ""
    canonical_id: str = ""
    model_name: str = ""
    device: str = "auto"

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

        self._finalize_metrics(valid)
        self._finalize_scores(valid)

    def _finalize_metrics(self, valid: list["RunResult"]) -> None:
        """Calcule les 5 moyennes de métriques."""
        latencies = _extract_metric(valid, "latency_s")

        self.latency_mean_s = _mean_or_zero(latencies)
        self.latency_stdev_s = _stdev_or_zero(latencies)
        self.ttft_mean_s = _mean_or_zero(_extract_metric(valid, "ttft_s"))
        self.tokens_per_s_mean = _mean_or_zero(
            _extract_metric(valid, "tokens_per_s")
        )
        self.vram_peak_mean_mb = _mean_or_zero(
            _extract_metric(valid, "vram_peak_mb")
        )
        self.ram_peak_mean_mb = _mean_or_zero(
            _extract_metric(valid, "ram_peak_mb")
        )

    def _finalize_scores(self, valid: list["RunResult"]) -> None:
        """Calcule les stats de score (mean, stdev, pass rate)."""
        scores = [r.score.score for r in valid if r.score is not None]
        self.score_mean = _mean_or_zero(scores)
        self.score_stdev = _stdev_or_zero(scores)
        self.pass_rate = (
            sum(1 for r in valid if r.score and r.score.passed) / len(valid)
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            # Identité canonique (pour jointure cross-benchmark)
            "spec_id": self.spec_id,
            "canonical_id": self.canonical_id,
            "backend": self.backend,
            "model_name": self.model_name,
            "device": self.device,
            "n_gpu_layers": self.n_gpu_layers,
            "task_id": self.task_id,
            # Stats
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


def _spec_id_for(backend: str) -> str:
    """Retourne le spec_id stable pour un backend donné."""
    return OLLAMA_SPEC_ID if backend == "ollama" else LLAMA_CPP_SPEC_ID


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
        spec_id=_spec_id_for(backend),
        canonical_id=CANONICAL_ID,
        model_name=llm.config.model_name,
        device=_device_from_gpu_layers(n_gpu_layers),
    )

    # Warmup (jeté)
    for i in range(warmup):
        await _run_once(
            llm, task, backend, n_gpu_layers,
            run_index=-1 - i, threshold=threshold,
        )

    # Runs mesurés
    for i in range(runs):
        run = await _run_once(
            llm, task, backend, n_gpu_layers,
            run_index=i, threshold=threshold,
        )
        cell.runs.append(run)

    cell.finalize()
    return cell


# ---------------------------------------------------------------------------
# ORCHESTRATION
# ---------------------------------------------------------------------------


async def _run_ollama_cells(
    tasks: list[dict[str, Any]],
    runs: int,
    warmup: int,
    threshold: float,
) -> list[CellSummary]:
    """Lance les cellules Ollama pour toutes les tâches."""
    print("🔧 Loading Ollama model...")
    ollama_llm = _build_ollama_llm()

    cells: list[CellSummary] = []
    for task in tasks:
        print(f"  📋 Ollama × {task['id']}")
        cell = await _run_cell(
            ollama_llm, task, "ollama", None,
            runs=runs, warmup=warmup, threshold=threshold,
        )
        cells.append(cell)
    return cells


async def _run_llama_cpp_cells(
    tasks: list[dict[str, Any]],
    gpu_variants: list[int],
    runs: int,
    warmup: int,
    threshold: float,
) -> list[CellSummary]:
    """Lance les cellules llama.cpp pour toutes les variantes GPU."""
    cells: list[CellSummary] = []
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
    tasks = load_tasks() if task_ids is None else [load_task(tid) for tid in task_ids]
    backends = backends or ["ollama", "llama_cpp"]
    gpu_variants = gpu_variants or LLAMA_CPP_GPU_VARIANTS

    cells: list[CellSummary] = []
    if "ollama" in backends:
        cells += await _run_ollama_cells(tasks, runs, warmup, threshold)
    if "llama_cpp" in backends:
        cells += await _run_llama_cpp_cells(
            tasks, gpu_variants, runs, warmup, threshold,
        )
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
    "CANONICAL_ID",
    "OLLAMA_SPEC_ID",
    "LLAMA_CPP_SPEC_ID",
]
