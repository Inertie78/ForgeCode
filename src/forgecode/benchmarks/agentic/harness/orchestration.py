# benchmarks/agentic/harness/orchestration.py

"""Orchestration : boucles sur specs × tâches."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from forgecode.benchmarks.agentic.orch_spec import (
    OrchSpec,
    load_orch_specs,
)
from forgecode.benchmarks.agentic.prompt_sources import PromptSource
from forgecode.benchmarks.agentic.spec import (
    LLMSpec,
    build_llm,
    load_specs,
    unload_llm,
)
from forgecode.benchmarks.agentic.tasks import load_task, load_tasks
from forgecode.benchmarks.agentic.workflow_orch import build_orchestrator
from forgecode.benchmarks.agentic.workspace import WorkspaceManager

from .constants import (
    DEFAULT_MAX_DEBUG_ATTEMPTS,
    DEFAULT_RUNS,
    DEFAULT_SANDBOX_TIMEOUT_S,
    DEFAULT_WARMUP,
)
from .runners import _run_cell, _run_cell_orch
from .summary import CellSummaryAgentic


def _load_tasks(
    task_ids: Optional[list[str]],
) -> list[dict]:
    """Charge les tâches (toutes ou filtrées par ids)."""
    if task_ids is None:
        return load_tasks()
    return [load_task(tid) for tid in task_ids]


# ---------------------------------------------------------------------------
# MODE LLM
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
    Lance le benchmark en mode llm (run_workflow direct).

    Args:
        specs              : specs à exécuter (None → toutes)
        task_ids           : ids des tâches (None → toutes)
        runs               : runs mesurés par cellule
        warmup             : runs de warmup (jetés)
        max_debug_attempts : itérations debugger max par workflow
        sandbox_timeout_s  : timeout par exécution sandbox
        verbose            : afficher la progression
        prompt_source      : source des prompts

    Returns:
        Liste de CellSummaryAgentic.
    """
    if specs is None:
        specs = load_specs()
    tasks = _load_tasks(task_ids)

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
                    print(f"  📋 {spec.spec_id} × {task['id']}")
                cell = await _run_cell(
                    llm, spec, task,
                    runs=runs,
                    warmup=warmup,
                    max_debug_attempts=max_debug_attempts,
                    sandbox_timeout_s=sandbox_timeout_s,
                    prompt_source=prompt_source,
                )
                cells.append(cell)
        finally:
            if verbose:
                print(f"  🧹 Unloading spec: {spec.spec_id}")
            unload_llm(llm)

    return cells


# ---------------------------------------------------------------------------
# MODE ORCH
# ---------------------------------------------------------------------------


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
    tasks = _load_tasks(task_ids)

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
                    orchestrator, spec, task,
                    runs=runs,
                    warmup=warmup,
                    sandbox_timeout_s=sandbox_timeout_s,
                )
                cells.append(cell)

    return cells
