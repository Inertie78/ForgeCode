# agents/orchestrator/planner_flow/review_injection.py

"""Inject an automatic ``review`` step before ``finish``.

Kept separate from ``flow.py`` to isolate the review injection
logic (which has its own rules and env var).

Design:
    - Idempotent: if a ``review`` step is already present, do nothing.
    - Can be disabled via ``FORGECODE_DISABLE_AUTO_REVIEW=1``.
    - Only injects if the plan has at least one edit step (otherwise
      a review is meaningless).
"""

from __future__ import annotations

import os
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PLAN INSPECTION
# ---------------------------------------------------------------------------


def plan_has_analysis_step(plan: dict[str, Any]) -> bool:
    """Return True if the plan contains an ``analysis`` step."""
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(s, dict) and s.get("type") == "analysis"
        for s in steps
    )


def plan_has_review_step(plan: dict[str, Any]) -> bool:
    """Return True if the plan already contains a ``review`` step."""
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(s, dict) and s.get("type") == "review"
        for s in steps
    )


def plan_has_edit_step(plan: dict[str, Any]) -> bool:
    """Return True if the plan contains at least one edit step."""
    from ..executor.review.plan_analyzer import plan_has_edits
    return plan_has_edits(plan)


# ---------------------------------------------------------------------------
# REVIEW INJECTION
# ---------------------------------------------------------------------------


def ensure_review_step(plan: dict[str, Any]) -> dict[str, Any]:
    """Inject a ``review`` step before ``finish`` if needed.

    A review step is injected only if:
        - ``FORGECODE_DISABLE_AUTO_REVIEW`` is not set to "1".
        - The plan has at least one edit step.
        - The plan does not already contain a ``review`` step.

    Args:
        plan: The plan dict (with ``steps`` list).

    Returns:
        A new plan dict with a ``review`` step injected (or the
        original plan if no injection is needed).
    """
    if os.environ.get("FORGECODE_DISABLE_AUTO_REVIEW") == "1":
        return plan

    if not plan_has_edit_step(plan):
        return plan

    if plan_has_review_step(plan):
        return plan

    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return plan

    finish_index = None
    for i, step in enumerate(steps):
        if isinstance(step, dict) and step.get("type") == "finish":
            finish_index = i
            break

    new_steps = list(steps)
    review_step = {"type": "review"}

    if finish_index is not None:
        new_steps.insert(finish_index, review_step)
    else:
        new_steps.append(review_step)

    new_plan = dict(plan)
    new_plan["steps"] = new_steps

    logger.info(
        "🔍 [PLANNER_FLOW] Injected automatic review step "
        "before finish (plan has edits, no review present)"
    )

    return new_plan


__all__ = [
    "ensure_review_step",
    "plan_has_analysis_step",
    "plan_has_edit_step",
    "plan_has_review_step",
]
