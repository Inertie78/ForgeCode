# benchmarks/agentic/harness/runners.py

"""Exécution d'un run et d'une cellule (llm + orch)."""

from __future__ import annotations

from typing import Any

from forgecode.benchmarks.agentic.orch_spec import OrchSpec
from forgecode.benchmarks.agentic.prompt_sources import PromptSource
from forgecode.benchmarks.agentic.scorer import WorkflowScore
from forgecode.benchmarks.agentic.spec import LLMSpec
from forgecode.benchmarks.agentic.workflow_llm import (
    WorkflowResult,
    run_workflow,
)
from forgecode.benchmarks.agentic.workflow_orch import run_workflow_orch

from .summary import CellSummaryAgentic


# ---------------------------------------------------------------------------
# RUN UNIQUE — MODE LLM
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
        return WorkflowResult(
            task_id=task.get("id", "unknown"),
            score=WorkflowScore(),
            steps=[],
            error=f"{type(exc).__name__}: {exc}",
        )


# ---------------------------------------------------------------------------
# RUN UNIQUE — MODE ORCH
# ---------------------------------------------------------------------------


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
        return WorkflowResult(
            task_id=task.get("id", "unknown"),
            score=WorkflowScore(),
            steps=[],
            error=f"{type(exc).__name__}: {exc}",
        )


# ---------------------------------------------------------------------------
# CELLULE — MODE LLM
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
    """Exécute une cellule (spec × task) en mode llm."""
    cell = CellSummaryAgentic(
        spec_id=spec.spec_id,
        task_id=task.get("id", "unknown"),
        backend=spec.backend,
        device=spec.device,
    )

    for _ in range(warmup):
        await _run_once(
            llm, task, max_debug_attempts, sandbox_timeout_s,
            prompt_source=prompt_source,
        )

    for _ in range(runs):
        result = await _run_once(
            llm, task, max_debug_attempts, sandbox_timeout_s,
            prompt_source=prompt_source,
        )
        cell.runs.append(result)

    cell.finalize()
    return cell


# ---------------------------------------------------------------------------
# CELLULE — MODE ORCH
# ---------------------------------------------------------------------------


async def _run_cell_orch(
    orchestrator: Any,
    spec: OrchSpec,
    task: dict[str, Any],
    runs: int,
    warmup: int,
    sandbox_timeout_s: float,
) -> CellSummaryAgentic:
    """Exécute une cellule en mode orch (1 OrchSpec × 1 tâche)."""
    cell = CellSummaryAgentic(
        spec_id=spec.spec_id,
        task_id=task.get("id", "unknown"),
        backend=spec.backend,
        device=spec.device,
    )

    for _ in range(warmup):
        await _run_once_orch(orchestrator, task, sandbox_timeout_s)

    for _ in range(runs):
        result = await _run_once_orch(
            orchestrator, task, sandbox_timeout_s
        )
        cell.runs.append(result)

    cell.finalize()
    return cell
