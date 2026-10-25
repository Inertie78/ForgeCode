# agents/orchestrator/executor/step/executor.py

"""Execution of a single step via the dispatcher.

Responsibility: orchestrate one step's execution by delegating each
concern to its dedicated module:

    - step_type.py       : normalisation + step storage
    - logging.py         : pre/post logging + deserialisation
    - analysis.py        : analysis metadata storage
    - pre_generation.py  : patch pre-generation (review steps)
    - dispatch.py        : dispatcher invocation

Public API:
    - execute_step : main entry point (imported by fix_verifier,
      retry_loop, and step/__init__.py)

The `_get_previous_step` helper (used to drive pre-generation for
review steps) is kept private and split into small pure functions
so that it stays under the Pylint/Xenon thresholds.
"""

from __future__ import annotations

from typing import Any

from .analysis import _handle_analysis_metadata
from .constants import STEP_TYPE_REVIEW
from .dispatch import _dispatch_step
from .logging import _log_context_before, _log_patch_after
from .pre_generation import _pre_generate_patch
from .step_type import _normalize_step_type, _store_last_step


# ---------------------------------------------------------------------------
# HELPERS — previous step lookup
#
# These helpers are pure (no side effects) and small (<= 3 branches
# each) so they stay well under Pylint/Xenon thresholds. They are
# called only by `_get_previous_step`.
# ---------------------------------------------------------------------------


def _find_index_by_identity(steps: list, current_step: dict) -> int:
    """Find the index of a step by object identity.

    Args:
        steps: List of steps in the plan.
        current_step: The step to look for (compared with `is`).

    Returns:
        The index of the matching step, or -1 if not found.
    """
    for idx, candidate in enumerate(steps):
        if isinstance(candidate, dict) and candidate is current_step:
            return idx
    return -1


def _find_index_by_content(steps: list, current_step: dict) -> int:
    """Find the index of a step by content match (type, tool, path).

    Used as a fallback when identity match fails (e.g. when the plan
    was serialised and deserialised, breaking object identity).

    Args:
        steps: List of steps in the plan.
        current_step: The step to look for (compared by content).

    Returns:
        The index of the matching step, or -1 if not found.
    """
    current_key = (
        current_step.get("type"),
        current_step.get("tool"),
        current_step.get("path"),
    )
    for idx, candidate in enumerate(steps):
        if not isinstance(candidate, dict):
            continue
        candidate_key = (
            candidate.get("type"),
            candidate.get("tool"),
            candidate.get("path"),
        )
        if candidate_key == current_key:
            return idx
    return -1


def _get_previous_by_index(steps: list, idx: int) -> dict | None:
    """Return the step at `idx - 1`, or None if idx is 0 or invalid.

    Args:
        steps: List of steps in the plan.
        idx: Index of the current step (strictly > 0 for a result).

    Returns:
        The previous step as a dict, or None if `idx <= 0` or the
        previous entry is not a dict.
    """
    if idx <= 0:
        return None
    prev = steps[idx - 1]
    return prev if isinstance(prev, dict) else None


def _get_previous_step(
    exec_ctx: Any,
    current_step: dict[str, Any],
) -> dict[str, Any] | None:
    """Return the step preceding `current_step` in the plan, or None.

    Returns None if:
        - exec_ctx or exec_ctx.plan is missing
        - current_step is not in the plan
        - current_step is the first step of the plan
    """
    plan = getattr(exec_ctx, "plan", None)
    if not isinstance(plan, dict):
        return None

    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return None

    # 1. Identity match (safest).
    idx = _find_index_by_identity(steps, current_step)
    if idx >= 0:
        return _get_previous_by_index(steps, idx)

    # 2. Content match (fallback for serialised plans).
    idx = _find_index_by_content(steps, current_step)
    return _get_previous_by_index(steps, idx)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------


async def execute_step(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    step: dict[str, Any],
    exec_ctx: Any,
) -> Any:
    """Execute a single step via the dispatcher.

    Handles the full lifecycle:
        1. Type normalisation + storage
        2. Pre-execution logging
        3. Analysis metadata storage
        4. (Review only) patch pre-generation from previous step
        5. Dispatch to the tool
        6. Post-execution logging

    Args:
        orch: Orchestrator instance.
        dispatcher: StepDispatcher instance.
        ctx: Context of the current agent.
        step: The step to execute (must be a dict).
        exec_ctx: ExecutionContext of the current plan.

    Returns:
        The tool result (type depends on the dispatched tool).

    Raises:
        TypeError: If `step` is not a dict.
    """
    if not isinstance(step, dict):
        raise TypeError("step must be a dict")

    step_type = _normalize_step_type(step)

    _store_last_step(step, ctx)
    _log_context_before(step_type, ctx)
    _handle_analysis_metadata(step_type, step, ctx)

    if step_type == STEP_TYPE_REVIEW:
        # Determine the PREVIOUS step (not the current one, which is
        # the review). The previous step tells us whether the file
        # was deleted/created/edited, which drives pre-generation.
        previous_step = _get_previous_step(exec_ctx, step)
        _pre_generate_patch(ctx, previous_step)

    result = await _dispatch_step(
        orch,
        dispatcher,
        ctx,
        step,
        exec_ctx,
    )

    _log_patch_after(step_type, ctx)

    return result


__all__ = [
    "execute_step",
]
