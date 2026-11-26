# agents/orchestrator/planner_flow/iteration.py

"""A single planner iteration.

An iteration:
    1. Generates a plan via the PlannerAgent.
    2. Runs the Architect (if the plan is complex).
    3. Prepares the plan (validation, cleanup).
    4. Injects read_file steps before edits.
    5. Injects an automatic review step before finish.
    6. Executes the plan and merges metadata.
    7. Interprets the execution result.
"""

from __future__ import annotations

from typing import Any

from ..executor import execute_plan
from ..metadata import merge_meta
from .architect import maybe_run_architect
from .execution_result import handle_execution_result
from .plan_generation import generate_plan
from .plan_validation import invalid_plan_meta, prepare_plan
from .read_injection import inject_reads_before_edits
from .review_injection import ensure_review_step, plan_has_analysis_step
from .logging import log_template as _log


async def _execute_and_merge(
    orch: Any,
    ctx: Any,
    plan: dict[str, Any],
    meta: dict[str, Any],
) -> tuple[Any, dict[str, Any]]:
    """Execute a plan and merge the execution metadata into ``meta``.

    Args:
        orch: Orchestrator instance.
        ctx: Agent context.
        plan: The plan dict.
        meta: Planner metadata (mutated in place).

    Returns:
        (result, meta_exec) tuple.
    """
    result, meta_exec = await execute_plan(orch, plan, ctx)
    merge_meta(meta, meta_exec)
    return result, meta_exec


async def run_iteration(
    orch: Any,
    ctx: Any,
    iteration: int,
    meta: dict[str, Any],
) -> tuple[str, Any]:
    """Run a full planner iteration.

    Args:
        orch: Orchestrator instance.
        ctx: Agent context.
        iteration: Current iteration number (1-indexed).
        meta: Planner metadata (mutated in place).

    Returns:
        (status, result) tuple. Status is one of:
            - "return" (terminal, result is the value)
            - "retry"  (loop should continue)
    """

     # Bloc 31 chantier 2 (D11) — opt-in AutonomousPlanner.
    # Par défaut (flag absent ou False), le chemin ci-dessous est
    # INCHANGÉ au caractère près.
    if getattr(orch.config, "use_autonomous_planner", False):
        from .autonomous_bridge import run_autonomous_iteration
        return await run_autonomous_iteration(orch, ctx, iteration, meta)

    plan, error_meta = await generate_plan(orch, ctx, iteration, meta)

    if plan is None:
        return (
            "return",
            (
                "[Planner] Invalid plan",
                error_meta or invalid_plan_meta("[Planner] Plan non structuré"),
            ),
        )

    await maybe_run_architect(orch, ctx, plan, meta)

    prepared_plan, prepare_error = prepare_plan(
        plan,
        user_input=getattr(ctx, "user_input", "") or "",
    )

    if prepare_error is not None:
        return (
            "return",
            (
                "[Planner] Invalid step format",
                prepare_error,
            ),
        )

    if prepared_plan is None:
        return (
            "return",
            (
                "[Planner] Invalid step format",
                invalid_plan_meta("[Planner] Plan non structuré"),
            ),
        )

    # Phase 5 — instrumentation: detect analysis step
    if plan_has_analysis_step(prepared_plan):
        meta["analysis_used"] = True
        meta["timeline"].append(
            _log(
                "PLANNER_ANALYSIS_DETECTED",
                "[PlannerFlow] Step analysis détecté dans le plan",
            )
        )

    # NEW: inject read_file before each write_file (multi-turn fix)
    prepared_plan = inject_reads_before_edits(prepared_plan)

    # NEW: inject automatic review step
    prepared_plan = ensure_review_step(prepared_plan)

    result, meta_exec = await _execute_and_merge(
        orch, ctx, prepared_plan, meta
    )

    status, result = handle_execution_result(
        result, meta_exec, ctx, meta
    )

    if status == "approved":
        return "return", (result, meta)

    # Review rejection is terminal (safety): no retry, rollback already
    # done by plan_runner because review_result is not approved.
    if status == "review_rejected":
        return "return", (result, meta)

    if status in {"rejected", "fix_required"}:
        return "retry", None

    return "return", (result, meta)

__all__ = ["run_iteration"]
