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

The public entry point is :func:`run_iteration`. It is a thin
orchestrator that delegates to private helpers; the helpers are pure
extractions of the pre-refactor code (bloc 31 / bloc 32 D19), with
no behavioural change. See ``docs/suivi/bloc_32/journal.md`` D19.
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
from .run_tests_injection import inject_run_tests
from .logging import log_template as _log

from forgecode.core.events.payloads import (
    PatchProposed,
    StepCompleted,
    StepStarted,
)
from forgecode.core.events.typed import emit_typed

# Type alias for the ``(status, result)`` pair returned by
# ``run_iteration`` and produced by the helpers below.
_IterationResult = tuple[str, Any]


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Plan generation
# ---------------------------------------------------------------------------

async def _generate_and_validate_plan(
    orch: Any,
    ctx: Any,
    iteration: int,
    meta: dict[str, Any],
) -> tuple[dict[str, Any] | None, _IterationResult | None]:
    """Generate a plan and handle generation failures.

    Returns:
        ``(plan, None)`` on success, ``(None, error_result)`` on
        failure. ``error_result`` is a complete ``(status, result)``
        pair, ready to be returned by :func:`run_iteration` as-is.
    """
    plan, error_meta = await generate_plan(orch, ctx, iteration, meta)

    if plan is None:
        return None, (
            "return",
            (
                "[Planner] Invalid plan",
                error_meta or invalid_plan_meta("[Planner] Plan non structuré"),
            ),
        )

    return plan, None


# ---------------------------------------------------------------------------
# Plan preparation
# ---------------------------------------------------------------------------

def _record_analysis_step(plan: dict[str, Any], meta: dict[str, Any]) -> None:
    """Record analysis-step detection in planner metadata (phase 5)."""
    if not plan_has_analysis_step(plan):
        return
    meta["analysis_used"] = True
    meta["timeline"].append(
        _log(
            "PLANNER_ANALYSIS_DETECTED",
            "[PlannerFlow] Step analysis détecté dans le plan",
        )
    )


async def _prepare_iteration_plan(
    orch: Any,
    ctx: Any,
    plan: dict[str, Any],
    meta: dict[str, Any],
) -> tuple[dict[str, Any] | None, _IterationResult | None]:
    """Run architect, validate, and instrument the generated plan.

    Returns:
        ``(prepared_plan, None)`` on success,
        ``(None, error_result)`` on failure. ``error_result`` is a
        complete ``(status, result)`` pair, ready to be returned by
        :func:`run_iteration` as-is.
    """
    await maybe_run_architect(orch, ctx, plan, meta)

    prepared_plan, prepare_error = prepare_plan(
        plan,
        user_input=getattr(ctx, "user_input", "") or "",
    )

    if prepare_error is not None:
        return None, ("return", ("[Planner] Invalid step format", prepare_error))

    if prepared_plan is None:
        return None, (
            "return",
            (
                "[Planner] Invalid step format",
                invalid_plan_meta("[Planner] Plan non structuré"),
            ),
        )

    _record_analysis_step(prepared_plan, meta)

    # NEW: inject read_file before each write_file (multi-turn fix)
    prepared_plan = inject_reads_before_edits(prepared_plan)

    # NEW: inject run_tests after last edit, before review (bug #2 fix)
    prepared_plan = inject_run_tests(prepared_plan)

    # NEW: inject automatic review step
    prepared_plan = ensure_review_step(prepared_plan)

    return prepared_plan, None


# ---------------------------------------------------------------------------
# Execution and status resolution
# ---------------------------------------------------------------------------

async def _execute_iteration(
    orch: Any,
    ctx: Any,
    plan: dict[str, Any],
    meta: dict[str, Any],
) -> tuple[str, Any]:
    """Execute the prepared plan and return ``(status, result)``."""
    # Émission StepStarted pour chaque step du plan (granularité plan-level).
    # Pour une granularité par-step réelle, il faudrait instrumenter
    # execute_plan lui-même (Phase A.2).
    for idx, step in enumerate(plan.get("steps", []) or []):
        await emit_typed(
            StepStarted(
                step_id=idx,
                step_type=str(step.get("type", "")),
                tool=str(step.get("tool", "")),
                description=str(step.get("description", "")),
            ),
            getattr(orch, "event_bus", None),
        )

    result, meta_exec = await _execute_and_merge(orch, ctx, plan, meta)

    success = bool(meta_exec.get("approved") or meta_exec.get("success"))
    await emit_typed(
        StepCompleted(
            step_id=-1,
            success=success,
            output_summary=str(meta_exec.get("summary", ""))[:500],
        ),
        getattr(orch, "event_bus", None),
    )

    patch = meta_exec.get("patch") or meta_exec.get("diff")
    if isinstance(patch, dict):
        await emit_typed(
            PatchProposed(
                path=str(patch.get("path", "")),
                diff_summary=str(patch.get("summary", ""))[:500],
            ),
            getattr(orch, "event_bus", None),
        )

    return handle_execution_result(result, meta_exec, ctx, meta)


def _resolve_iteration_status(
    status: str,
    result: Any,
    meta: dict[str, Any],
) -> _IterationResult:
    """Resolve the execution status into the iteration return value.

    Args:
        status: One of ``"approved"``, ``"review_rejected"``,
            ``"rejected"``, ``"fix_required"``, or any other value
            (treated as terminal).
        result: The execution result (meaningful only for terminal
            statuses).
        meta: Planner metadata.

    Returns:
        The ``(status, result)`` tuple expected by the caller of
        :func:`run_iteration`.
    """
    if status == "approved":
        return "return", (result, meta)

    # Review rejection is terminal (safety): no retry, rollback
    # already done by plan_runner because review_result is not
    # approved.
    if status == "review_rejected":
        return "return", (result, meta)

    if status in {"rejected", "fix_required"}:
        return "retry", None

    return "return", (result, meta)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

async def run_iteration(
    orch: Any,
    ctx: Any,
    iteration: int,
    meta: dict[str, Any],
) -> _IterationResult:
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
    # Le bridge est isolé : si le flag est absent ou False, le
    # chemin classique ci-dessous s'exécute comme avant le refactoring
    # du bloc 32 (D19). Les helpers privés sont des extractions pures,
    # sans changement de comportement.
    if getattr(orch.config, "use_autonomous_planner", False):
        from .autonomous_bridge import run_autonomous_iteration

        return await run_autonomous_iteration(orch, ctx, iteration, meta)

    plan, generation_error = await _generate_and_validate_plan(
        orch, ctx, iteration, meta
    )
    if generation_error is not None:
        return generation_error

    # ``_generate_and_validate_plan`` guarantees ``plan`` is not None
    # when ``generation_error`` is None.
    assert plan is not None

    prepared_plan, preparation_error = await _prepare_iteration_plan(
        orch, ctx, plan, meta
    )
    if preparation_error is not None:
        return preparation_error

    # ``_prepare_iteration_plan`` guarantees ``prepared_plan`` is not
    # None when ``preparation_error`` is None.
    assert prepared_plan is not None

    status, result = await _execute_iteration(
        orch, ctx, prepared_plan, meta
    )
    return _resolve_iteration_status(status, result, meta)


__all__ = ["run_iteration"]
