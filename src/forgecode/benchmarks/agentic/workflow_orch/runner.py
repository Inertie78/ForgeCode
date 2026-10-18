# benchmarks/agentic/workflow_orch/runner.py

"""Point d'entrée : run_workflow_orch."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.agentic.power_monitor import measure_power
from forgecode.benchmarks.agentic.scorer import (
    WorkflowScore,
    WorkflowStep,
)
from forgecode.benchmarks.agentic.workflow_llm import (
    STEP_TESTER,
    WorkflowResult,
)
from forgecode.core.logger import LoggerManager

from .audit import OrchRunContext
from .constants import DEFAULT_SANDBOX_TIMEOUT_S, STEP_ORCH
from .extraction import _ExtractionResult, _extract_solution
from .generator import _build_default_tests
from .quality_measure import list_quality_files, measure_quality
from .sandbox_helpers import run_sandbox_with_debugger
from .scoring_helpers import (
    finalize_with_quality,
    handle_no_code_error,
)
from .workspace import (
    _cleanup_new_files,
    _snapshot_files,
    _write_initial_files,
)


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _prepare_workspace(
    orchestrator: Any,
    task: dict[str, Any],
    workspace: Optional[Path],
) -> tuple[Path, set[Path]]:
    """Prepare the workspace: resolve, snapshot, write initial files,
    remove stale solution.py.

    Returns:
        (workspace, files_before)
    """
    if workspace is None:
        workspace = Path(orchestrator.config.workspace_root)

    files_before = _snapshot_files(workspace)

    solution_path = workspace / "solution.py"
    if solution_path.exists():
        solution_path.unlink()

    _write_initial_files(workspace, task)
    return workspace, files_before


def _extract_agents_meta(meta: dict[str, Any]) -> dict[str, Any]:
    """Build the agent instrumentation dict from `meta`."""
    return {
        "architect_used": bool(meta.get("architect_used", False)),
        "analysis_used": bool(meta.get("analysis_used", False)),
        "debugger_used": meta.get("debug_result") is not None,
        "reviewer_used": meta.get("review_result") is not None,
        "timeline": list(meta.get("timeline", [])),
    }


async def _run_orchestrator(
    orchestrator: Any,
    prompt: str,
) -> tuple[Any, dict[str, Any], float]:
    """Run the orchestrator and measure elapsed time.

    Returns:
        (result, meta, elapsed_s)
    """
    ctx = orchestrator.context_factory.create(prompt)
    start = time.perf_counter()
    result, meta = await orchestrator.handle_with_meta(ctx)
    elapsed = time.perf_counter() - start
    return result, meta, elapsed


def _prepare_code_and_tests(
    workspace: Path,
    task: dict[str, Any],
    task_id: str,
    steps: list[WorkflowStep],
) -> tuple[Optional[str], Optional[_ExtractionResult], Optional[str]]:
    """Extract the code and build the tester step.

    Returns:
        (error, extraction, tests) — error != None on failure.
    """
    extraction = _extract_solution(workspace, task, task_id)

    if extraction.error:
        steps.append(WorkflowStep("no_code", code=""))
        return extraction.error, extraction, None

    if extraction.code_step is None:
        return (
            "Internal error: extraction returned no code_step",
            extraction,
            None,
        )

    steps.append(extraction.code_step)
    tests = _build_default_tests(task, extraction.code)
    steps.append(WorkflowStep(STEP_TESTER, code=tests))
    return None, extraction, tests


def _log_agents_used(task_id: str, meta_agents: dict[str, Any]) -> None:
    """Log the agents used for this run (excluding the timeline).

    Extracted from `_run_workflow_body` (R0914): keeps the variable
    count under 21 by moving the log call to its own function.
    """
    logger.info(
        "🧪 [BENCH] task=%s agents_used=%s",
        task_id,
        {k: v for k, v in meta_agents.items() if k != "timeline"},
    )


async def _handle_orchestrator_failure(
    task_id: str,
    steps: list[WorkflowStep],
    exc: Exception,
) -> WorkflowResult:
    """Build a failed WorkflowResult when the orchestrator raises.

    Extracted from `_run_workflow_body` (R0914).
    """
    error = f"{type(exc).__name__}: {exc}"
    return WorkflowResult(
        task_id=task_id,
        score=WorkflowScore(),
        steps=steps,
        error=error,
    )


# ---------------------------------------------------------------------------
# POINT D'ENTRÉE
# ---------------------------------------------------------------------------


async def run_workflow_orch(
    orchestrator: Any,
    task: dict[str, Any],
    *,
    sandbox_timeout_s: float = DEFAULT_SANDBOX_TIMEOUT_S,
    workspace: Optional[Path] = None,
    max_debug_attempts: int = 2,
) -> WorkflowResult:
    """Run an agentic workflow via AgentOrchestrator.

    The orchestrator writes into `orchestrator.config.workspace_root`
    (configured at creation). We read the produced file, then delete
    it so it doesn't pollute the next run.

    Snapshot BEFORE: we capture the files present at the root.
    Cleanup AFTER: we delete only the files that were created.

    Debugger loop: if the sandbox fails, the debugger is called up to
    `max_debug_attempts` times to fix the code.
    """
    task_id = task.get("id", "unknown")
    steps: list[WorkflowStep] = []

    workspace, files_before = _prepare_workspace(
        orchestrator, task, workspace,
    )

    # #31-bis — quality BEFORE
    tools = getattr(orchestrator, "tools", None)
    quality_files = list_quality_files(task)
    quality_before = await measure_quality(
        tools, workspace, quality_files,
    )

    with measure_power() as power_total:
        try:
            result = await _run_workflow_body(
                orchestrator, task, task_id, steps, workspace,
                sandbox_timeout_s, max_debug_attempts,
                tools, quality_files, quality_before,
            )
        finally:
            _cleanup_new_files(workspace, files_before)

    result.score.total_power_wh = power_total.total_wh
    result.score.power_details = power_total.to_dict()
    return result

# TODO(chantier): décomposer _run_workflow_body en sous-fonctions
# (extraction actuelle : 21 vars locales, seuil Pylint 20).
# Piste : extraire la branche "no code error" + le scoring dans
# des helpers dédiés (déjà partiellement fait dans scoring_helpers.py).
async def _run_workflow_body( # pylint: disable=too-many-locals
    orchestrator: Any,
    task: dict[str, Any],
    task_id: str,
    steps: list[WorkflowStep],
    workspace: Path,
    sandbox_timeout_s: float,
    max_debug_attempts: int,
    tools: Any,
    quality_files: list[str],
    quality_before: Any,
) -> WorkflowResult:
    """Body of `run_workflow_orch` (without measure_power / cleanup).

    Extracted to reduce the branch count (R0912).
    """
    prompt = task.get("description", "") or task.get("user_prompt", "")

    try:
        result, meta, elapsed = await _run_orchestrator(
            orchestrator, prompt,
        )
    except Exception as exc:  # noqa: BLE001
        return await _handle_orchestrator_failure(task_id, steps, exc)

    meta_agents = _extract_agents_meta(meta)
    _log_agents_used(task_id, meta_agents)
    steps.append(WorkflowStep(STEP_ORCH, code=str(result)[:500]))

    error, extraction, tests = _prepare_code_and_tests(
        workspace, task, task_id, steps,
    )
    if error or extraction is None:
        return await handle_no_code_error(
            task_id, steps, error or "unknown error",
            task, tools, workspace, quality_files, quality_before,
            meta_agents,
        )

    await run_sandbox_with_debugger(
        extraction, tests or "", task, sandbox_timeout_s,
        orchestrator, max_attempts=max_debug_attempts,
    )

    score = await finalize_with_quality(
        steps, task, tests or "", meta_agents,
        tools, workspace, quality_files, quality_before,
    )

    run_ctx = OrchRunContext(
        workspace=workspace,
        prompt=prompt,
        result=result,
        meta=meta,
        elapsed_s=elapsed,
    )
    logger.debug("🧪 [BENCH] run_ctx=%s", run_ctx.to_dict())

    return WorkflowResult(
        task_id=task_id, score=score, steps=steps, error=error,
    )


def run_workflow_orch_sync(
    orchestrator: Any,
    task: dict[str, Any],
    **kwargs: Any,
) -> WorkflowResult:
    """Synchronous wrapper."""
    import asyncio

    return asyncio.run(run_workflow_orch(orchestrator, task, **kwargs))
