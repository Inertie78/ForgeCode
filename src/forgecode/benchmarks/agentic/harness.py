# benchmarks/agentic/harness.py

"""
Harnais du benchmark agentique.

Orchestre l'exécution de workflows agentiques sur :
    - plusieurs specs LLM (spec.py)
    - plusieurs tâches (tasks/*.json)
    - N runs par cellule (+ warmup)

Collecte les WorkflowResult et les agrège en CellSummaryAgentic.

Responsabilités :
    - charger les tâches (benchmarks.agentic.tasks)
    - charger les specs (benchmarks.agentic.spec)
    - exécuter N runs + warmup par cellule (spec × tâche)
    - libérer la VRAM entre les specs (unload_llm)
    - agréger les métriques en CellSummaryAgentic

Ne fait pas :
    - l'exécution du workflow (voir workflow_llm.py)
    - le scoring détaillé (voir scorer.py)
    - le rendu markdown (voir report.py)
    - le CLI (voir run.py)

Design :
    - une cellule = (spec, task)
    - warmup jeté, puis N runs mesurés
    - une erreur sur un run ne casse pas le benchmark
    - libération VRAM entre les specs (sinon OOM au 2e modèle)
    - le harness ne connaît ni backend, ni modèle, ni device
"""

from __future__ import annotations

import asyncio
import statistics
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from forgecode.benchmarks.agentic.prompt_sources import PromptSource

from forgecode.benchmarks.agentic.spec import (
    LLMSpec,
    build_llm,
    load_specs,
    unload_llm,
)
from forgecode.benchmarks.agentic.tasks import load_task, load_tasks
from forgecode.benchmarks.agentic.workflow_llm import (
    WorkflowResult,
    run_workflow,
)

from forgecode.benchmarks.agentic.orch_spec import (
    OrchSpec,
    load_orch_specs,
)
from forgecode.benchmarks.agentic.workflow_orch import (
    build_orchestrator,
    run_workflow_orch,
)
from forgecode.benchmarks.agentic.workspace import WorkspaceManager

# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_RUNS = 1
DEFAULT_WARMUP = 0
DEFAULT_MAX_DEBUG_ATTEMPTS = 3
DEFAULT_SANDBOX_TIMEOUT_S = 10.0


# ---------------------------------------------------------------------------
# HELPERS STATISTIQUES
# ---------------------------------------------------------------------------

def _mean_optional(values: list[Any]) -> float:
    """Moyenne en ignorant les None (retourne 0.0 si vide)."""
    filtered = [v for v in values if v is not None]
    return _mean_or_zero(filtered)

def _mean_or_zero(values: list[float]) -> float:
    """Moyenne ou 0.0 si la liste est vide."""
    return statistics.mean(values) if values else 0.0


def _stdev_or_zero(values: list[float]) -> float:
    """Écart-type ou 0.0 si moins de 2 valeurs."""
    return statistics.stdev(values) if len(values) > 1 else 0.0


def _rate(items: list[Any], predicate: Callable[[Any], bool]) -> float:
    """Taux d'items satisfaisant le prédicat (0.0 si liste vide)."""
    if not items:
        return 0.0
    return sum(1 for x in items if predicate(x)) / len(items)


def _mean_attr(items: list[Any], attr: str) -> float:
    """Moyenne d'un attribut sur une liste d'objets."""
    return _mean_or_zero([getattr(x, attr) for x in items])


# ---------------------------------------------------------------------------
# RÉSULTATS
# ---------------------------------------------------------------------------


@dataclass
class CellSummaryAgentic:  # pylint: disable=too-many-instance-attributes
    """
    Résumé statistique d'une cellule (spec × tâche).
    ...
    """

    spec_id: str
    task_id: str
    backend: str = ""
    device: str = ""

    runs: list[WorkflowResult] = field(default_factory=list)

    # Stats agrégées (calculées dans finalize())
    n_runs: int = 0
    n_errors: int = 0
    pass_rate: float = 0.0
    score_mean: float = 0.0
    score_stdev: float = 0.0

    turns_mean: float = 0.0
    errors_found_mean: float = 0.0
    errors_fixed_mean: float = 0.0
    false_positives_mean: float = 0.0

    reviewer_ok_rate: float = 0.0
    reviewer_agreement_rate: float = 0.0
    debugger_used_rate: float = 0.0
    markdown_stripped_rate: float = 0.0

    total_time_mean_s: float = 0.0
    total_power_mean_wh: float = 0.0   # ← NOUVEAU (énergie moyenne Wh)

    # --- Phase 6 : qualité (optionnelle, agrégée si présente) ---
    pylint_before_mean: float = 0.0
    pylint_after_mean: float = 0.0
    pylint_delta_mean: float = 0.0
    quality_regressions: int = 0
    quality_improvements: int = 0
    complexity_introduced: int = 0
    n_quality_measured: int = 0

    def finalize(self) -> None:
        """Calcule les stats agrégées à partir des runs."""
        self.n_runs = len(self.runs)
        self.n_errors = sum(1 for r in self.runs if r.error)

        valid = [r for r in self.runs if r.error is None]
        if not valid:
            return

        score_objs = [r.score for r in valid]
        scores = [r.score.score_final for r in valid]

        # --- Score global ---
        self.score_mean = _mean_or_zero(scores)
        self.score_stdev = _stdev_or_zero(scores)
        self.pass_rate = _rate(valid, lambda r: r.score.success_final)

        # --- Compteurs d'erreurs / tours ---
        self.turns_mean = _mean_attr(score_objs, "turns")
        self.errors_found_mean = _mean_attr(
            score_objs, "errors_found_total"
        )
        self.errors_fixed_mean = _mean_attr(
            score_objs, "errors_fixed_total"
        )
        self.false_positives_mean = _mean_attr(
            score_objs, "false_positives"
        )

        # --- Reviewer ---
        self.reviewer_ok_rate = _rate(
            valid, lambda r: r.score.reviewer_verdict == "ok"
        )

        reviewer_agrees = [
            r for r in valid
            if r.score.reviewer_agrees_with_sandbox is not None
        ]
        if reviewer_agrees:
            self.reviewer_agreement_rate = _rate(
                reviewer_agrees,
                lambda r: bool(r.score.reviewer_agrees_with_sandbox),
            )
        else:
            self.reviewer_agreement_rate = 1.0

        # --- Debugger ---
        self.debugger_used_rate = _rate(
            valid,
            lambda r: any(s.step_name == "debugger" for s in r.steps),
        )

        # --- Markdown strippé ---
        self.markdown_stripped_rate = _rate(
            valid,
            lambda r: any(
                s.sandbox is not None and s.sandbox.markdown_stripped
                for s in r.steps
            ),
        )

        # --- Temps total ---
        self.total_time_mean_s = _mean_attr(score_objs, "total_time_s")

        # --- NOUVEAU : puissance moyenne ---
        power_values = [
            s.total_power_wh for s in score_objs
            if s.total_power_wh and s.total_power_wh > 0
        ]
        self.total_power_mean_wh = (
            _mean_or_zero(power_values) if power_values else 0.0
        )

        # --- Phase 6 : qualité (optionnelle) ---
        self._finalize_quality(score_objs)

    def _finalize_quality(self, score_objs: list[Any]) -> None:
        """Agrège les métriques qualité (aucune si absentes)."""
        quality_scores = [
            s for s in score_objs
            if s.quality_metrics is not None
        ]
        self.n_quality_measured = len(quality_scores)

        if not quality_scores:
            return

        self._apply_quality_means(quality_scores)
        self._apply_quality_counters(quality_scores)

    def _apply_quality_means(self, scores: list[Any]) -> None:
        """Calcule les 3 moyennes pylint."""
        metrics = [s.quality_metrics for s in scores]
        self.pylint_before_mean = _mean_optional(
            [m.pylint_before for m in metrics]
        )
        self.pylint_after_mean = _mean_optional(
            [m.pylint_after for m in metrics]
        )
        self.pylint_delta_mean = _mean_optional(
            [m.pylint_delta for m in metrics]
        )

    def _apply_quality_counters(self, scores: list[Any]) -> None:
        """Calcule les 3 compteurs qualité."""
        self.quality_regressions = sum(
            1 for s in scores if s.quality_regression
        )
        self.quality_improvements = sum(
            1 for s in scores if s.quality_improved
        )
        self.complexity_introduced = sum(
            1 for s in scores if s.complexity_introduced
        )

    def to_dict(self, include_runs: bool = False) -> dict[str, Any]:
        d: dict[str, Any] = {
            "spec_id": self.spec_id,
            "task_id": self.task_id,
            "backend": self.backend,
            "device": self.device,
            "n_runs": self.n_runs,
            "n_errors": self.n_errors,
            "pass_rate": round(self.pass_rate, 3),
            "score_mean": round(self.score_mean, 3),
            "score_stdev": round(self.score_stdev, 3),
            "turns_mean": round(self.turns_mean, 2),
            "errors_found_mean": round(self.errors_found_mean, 2),
            "errors_fixed_mean": round(self.errors_fixed_mean, 2),
            "false_positives_mean": round(self.false_positives_mean, 2),
            "reviewer_ok_rate": round(self.reviewer_ok_rate, 3),
            "reviewer_agreement_rate": round(
                self.reviewer_agreement_rate, 3
            ),
            "debugger_used_rate": round(self.debugger_used_rate, 3),
            "markdown_stripped_rate": round(
                self.markdown_stripped_rate, 3
            ),
            "pylint_before_mean": round(self.pylint_before_mean, 2),
            "pylint_after_mean": round(self.pylint_after_mean, 2),
            "pylint_delta_mean": round(self.pylint_delta_mean, 3),
            "quality_regressions": self.quality_regressions,
            "quality_improvements": self.quality_improvements,
            "complexity_introduced": self.complexity_introduced,
            "n_quality_measured": self.n_quality_measured,
            "total_time_mean_s": round(self.total_time_mean_s, 3),
            "total_power_mean_wh": self.total_power_mean_wh,   # ← NOUVEAU
        }
        if include_runs:
            d["runs"] = [r.to_dict() for r in self.runs]
        return d


# ---------------------------------------------------------------------------
# EXÉCUTION D'UN RUN
# ---------------------------------------------------------------------------
async def _run_once(
    llm: Any,
    task: dict[str, Any],
    max_debug_attempts: int,
    sandbox_timeout_s: float,
    prompt_source: PromptSource | None = None,
) -> WorkflowResult:
    """
    Exécute un workflow unique.

    Ne lève jamais : capture les exceptions dans WorkflowResult.error.
    """
    try:
        return await run_workflow(
            llm,
            task,
            max_debug_attempts=max_debug_attempts,
            sandbox_timeout_s=sandbox_timeout_s,
            prompt_source=prompt_source,
        )
    except Exception as exc:  # noqa: BLE001
        # run_workflow capture déjà, ceci est une ceinture+bretelles
        from forgecode.benchmarks.agentic.scorer import WorkflowScore

        return WorkflowResult(
            task_id=task.get("id", "unknown"),
            score=WorkflowScore(),
            steps=[],
            error=f"{type(exc).__name__}: {exc}",
        )


# ---------------------------------------------------------------------------
# EXÉCUTION D'UNE CELLULE
# ---------------------------------------------------------------------------
async def _run_cell(
    llm: Any,
    spec: LLMSpec,
    task: dict[str, Any],
    runs: int,
    warmup: int,
    max_debug_attempts: int,
    sandbox_timeout_s: float,
    prompt_source: PromptSource | None = None,
) -> CellSummaryAgentic:
    """
    Exécute une cellule (spec × task).

    Warmup : runs jetés (chauffage du modèle).
    Runs : runs mesurés.
    """

    cell = CellSummaryAgentic(
        spec_id=spec.spec_id,
        task_id=task.get("id", "unknown"),
        backend=spec.backend,
        device=spec.device,
    )

    # Warmup (jeté)
    for _ in range(warmup):
        await _run_once(
            llm, task, max_debug_attempts, sandbox_timeout_s,
            prompt_source=prompt_source,
        )

    # Runs mesurés
    for _ in range(runs):
        result = await _run_once(
            llm, task, max_debug_attempts, sandbox_timeout_s,
            prompt_source=prompt_source,
        )
        cell.runs.append(result)

    cell.finalize()
    return cell

async def _run_cell_orch(
    orchestrator: Any,
    spec: OrchSpec,
    task: dict[str, Any],
    runs: int,
    warmup: int,
    sandbox_timeout_s: float,
) -> CellSummaryAgentic:
    """
    Exécute une cellule en mode orch (1 OrchSpec × 1 tâche).

    Warmup : runs jetés (chauffage).
    Runs : runs mesurés.
    """
    cell = CellSummaryAgentic(
        spec_id=spec.spec_id,
        task_id=task.get("id", "unknown"),
        backend=spec.backend,
        device=spec.device,
    )

    # Warmup
    for _ in range(warmup):
        await _run_once_orch(orchestrator, task, sandbox_timeout_s)

    # Runs mesurés
    for _ in range(runs):
        result = await _run_once_orch(
            orchestrator, task, sandbox_timeout_s
        )
        cell.runs.append(result)

    cell.finalize()
    return cell


async def _run_once_orch(
    orchestrator: Any,
    task: dict[str, Any],
    sandbox_timeout_s: float,
) -> WorkflowResult:
    """Exécute un workflow orch unique, sans lever d'exception."""
    try:
        return await run_workflow_orch(
            orchestrator,
            task,
            sandbox_timeout_s=sandbox_timeout_s,
        )
    except Exception as exc:  # noqa: BLE001
        from forgecode.benchmarks.agentic.scorer import WorkflowScore

        return WorkflowResult(
            task_id=task.get("id", "unknown"),
            score=WorkflowScore(),
            steps=[],
            error=f"{type(exc).__name__}: {exc}",
        )


# ---------------------------------------------------------------------------
# ORCHESTRATION
# ---------------------------------------------------------------------------
async def run_benchmark_agentic(
    specs: Optional[list[LLMSpec]] = None,
    task_ids: Optional[list[str]] = None,
    runs: int = DEFAULT_RUNS,
    warmup: int = DEFAULT_WARMUP,
    max_debug_attempts: int = DEFAULT_MAX_DEBUG_ATTEMPTS,
    sandbox_timeout_s: float = DEFAULT_SANDBOX_TIMEOUT_S,
    verbose: bool = True,
    prompt_source: PromptSource | None = None,
) -> list[CellSummaryAgentic]:
    """
    Args:
        specs              : specs à exécuter (None → toutes celles de specs.json)
        task_ids           : ids des tâches (None → toutes)
        runs               : nombre de runs mesurés par cellule
        warmup             : nombre de runs de warmup (jetés)
        max_debug_attempts : itérations debugger max par workflow
        sandbox_timeout_s  : timeout par exécution sandbox
        verbose            : afficher la progression
        prompt_source      : source des prompts (None → BenchPromptSource).
                             Passer ProdPromptSource pour le mode llm-prod.

    Returns:
        Liste de CellSummaryAgentic.
    """
    if specs is None:
        specs = load_specs()

    if task_ids is None:
        tasks = load_tasks()
    else:
        tasks = [load_task(tid) for tid in task_ids]

    cells: list[CellSummaryAgentic] = []

    for spec in specs:
        if verbose:
            print(
                f"\n🔧 Loading spec: {spec.spec_id} "
                f"({spec.backend}/{spec.device})"
            )

        try:
            llm = build_llm(spec)
        except Exception as exc:  # noqa: BLE001
            print(f"  ❌ Failed to load spec {spec.spec_id}: {exc}")
            continue

        try:
            for task in tasks:
                if verbose:
                    print(
                        f"  📋 {spec.spec_id} × {task['id']}"
                    )
                cell = await _run_cell(
                    llm,
                    spec,
                    task,
                    runs=runs,
                    warmup=warmup,
                    max_debug_attempts=max_debug_attempts,
                    sandbox_timeout_s=sandbox_timeout_s,
                    prompt_source=prompt_source,
                )
                cells.append(cell)
        finally:
            # Libère VRAM/RAM avant la spec suivante
            if verbose:
                print(f"  🧹 Unloading spec: {spec.spec_id}")
            unload_llm(llm)

    return cells


async def run_benchmark_orch(
    orch_specs: Optional[list[OrchSpec]] = None,
    task_ids: Optional[list[str]] = None,
    runs: int = DEFAULT_RUNS,
    warmup: int = DEFAULT_WARMUP,
    sandbox_timeout_s: float = DEFAULT_SANDBOX_TIMEOUT_S,
    verbose: bool = True,
    workspace_root: Optional[Path] = None,
) -> list[CellSummaryAgentic]:
    """
    Lance le benchmark en mode orch (via AgentOrchestrator).

    Args:
        orch_specs        : configs à tester (None → [models.json])
        task_ids          : ids des tâches (None → toutes)
        runs              : runs mesurés par cellule
        warmup            : runs de warmup (jetés)
        sandbox_timeout_s : timeout par exécution sandbox
        verbose           : afficher la progression
        workspace_root    : racine du workspace (None → "workspace")

    Returns:
        Liste de CellSummaryAgentic.
    """
    if orch_specs is None:
        orch_specs = load_orch_specs()

    if task_ids is None:
        tasks = load_tasks()
    else:
        tasks = [load_task(tid) for tid in task_ids]

    # Backup le workspace avant (restore après)
    workspace = workspace_root or Path("workspace")
    cells: list[CellSummaryAgentic] = []

    with WorkspaceManager(workspace):
        for spec in orch_specs:
            if verbose:
                print(
                    f"\n🔧 Loading orch spec: {spec.spec_id} "
                    f"({spec.models_config_path})"
                )

            try:
                orchestrator = build_orchestrator(
                    models_config_path=spec.models_config_path,
                    workspace_root=workspace,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"  ❌ Failed to build orchestrator: {exc}")
                continue

            for task in tasks:
                if verbose:
                    print(f"  📋 {spec.spec_id} × {task['id']}")
                cell = await _run_cell_orch(
                    orchestrator,
                    spec,
                    task,
                    runs=runs,
                    warmup=warmup,
                    sandbox_timeout_s=sandbox_timeout_s,
                )
                cells.append(cell)

    return cells


def run_benchmark_agentic_sync(
    **kwargs: Any,
) -> list[CellSummaryAgentic]:
    """Wrapper synchrone (usage depuis script)."""
    return asyncio.run(run_benchmark_agentic(**kwargs))


def run_benchmark_orch_sync(
    **kwargs: Any,
) -> list[CellSummaryAgentic]:
    """Wrapper synchrone (mode orch)."""
    return asyncio.run(run_benchmark_orch(**kwargs))


__all__ = [
    "CellSummaryAgentic",
    "run_benchmark_agentic",
    "run_benchmark_agentic_sync",
    "run_benchmark_orch_sync",
    "run_benchmark_orch",
    "DEFAULT_RUNS",
    "DEFAULT_WARMUP",
    "DEFAULT_MAX_DEBUG_ATTEMPTS",
    "DEFAULT_SANDBOX_TIMEOUT_S",
]
