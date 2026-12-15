# agents/orchestrator/planner_flow/run_tests_injection.py

"""Inject an automatic ``run_tests`` step after any edit.

This is the deterministic complement to the bug #1 AST veto:
the reviewer rejects a ``write_file`` with missing imports, but
without an explicit ``run_tests`` in the plan, the agent has no
signal to know whether its fix actually works. This module closes
the loop by injecting ``run_tests`` right after the edit and before
the automatic review step.

Design:
    - Pure function (no side effects beyond logging).
    - Idempotent: if a ``run_tests`` step is already present, do
      nothing.
    - Conditional: only injects if the plan contains at least one
      edit step (otherwise a test run is meaningless).
    - Can be disabled via ``FORGECODE_DISABLE_AUTO_RUN_TESTS=1``.

Position in the plan:
    The ``run_tests`` step is inserted **before** the automatic
    ``review`` step (if present) and **after** the last edit step.
    Rationale: ``run_tests`` is a deterministic signal (exit code),
    the review is an LLM signal (less reliable). Placing the
    deterministic signal first lets the review see the test result
    and adjust its verdict accordingly.

Scope of ``_EDIT_TOOLS``:
    Same set as ``read_injection._EDIT_TOOLS``: any tool that
    modifies a file and produces code the tests can validate. The
    list is duplicated here rather than imported to keep the two
    modules independently testable (and to allow the sets to diverge
    in the future without coupling).
"""

from __future__ import annotations

import os
from typing import Any

from forgecode.core.logger import LoggerManager

from .review_injection import plan_has_edit_step

logger = LoggerManager.get_logger(__name__)


# Tools that modify a file and produce code the tests can validate.
# Mirrors ``read_injection._EDIT_TOOLS`` (kept in sync manually —
# the two sets are intentionally decoupled for independent testing).
_EDIT_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "edit_file",
    "generate_patch_from_instructions",
    "extract_to_file",
    "auto_refactor",
})

# Step type used by the test handler. Kept as a module constant so
# the injection logic and the tests agree on the exact string.
_RUN_TESTS_STEP_TYPE = "test"
_RUN_TESTS_TOOL = "run_tests"


# ---------------------------------------------------------------------------
# PLAN INSPECTION
# ---------------------------------------------------------------------------


def plan_has_run_tests_step(plan: dict[str, Any]) -> bool:
    """Return True if the plan already contains a ``run_tests`` step."""
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(s, dict)
        and s.get("type") == _RUN_TESTS_STEP_TYPE
        and s.get("tool") == _RUN_TESTS_TOOL
        for s in steps
    )


def _find_last_edit_index(steps: list[Any]) -> int | None:
    """Return the index of the last edit step, or None if none."""
    last = None
    for i, step in enumerate(steps):
        if (
            isinstance(step, dict)
            and step.get("tool") in _EDIT_TOOLS
        ):
            last = i
    return last


def _find_review_index(steps: list[Any]) -> int | None:
    """Return the index of the first review step, or None."""
    for i, step in enumerate(steps):
        if isinstance(step, dict) and step.get("type") == "review":
            return i
    return None


# ---------------------------------------------------------------------------
# RUN_TESTS INJECTION
# ---------------------------------------------------------------------------


def inject_run_tests(plan: dict[str, Any]) -> dict[str, Any]:
    """Inject a ``run_tests`` step after the last edit and before review.

    A ``run_tests`` step is injected only if:
        - ``FORGECODE_DISABLE_AUTO_RUN_TESTS`` is not set to "1".
        - The plan contains at least one edit step.
        - The plan does not already contain a ``run_tests`` step.

    Position:
        - After the last edit step.
        - Before the first review step (if any).
        - Before ``finish`` (if no review step is present).

    Args:
        plan: The plan dict, with a ``steps`` list. Other keys are
            preserved as-is.

    Returns:
        A **new** plan dict with the ``run_tests`` step injected
        (or the original plan if no injection is needed). The
        original ``plan`` is not mutated.
    """
    if os.environ.get("FORGECODE_DISABLE_AUTO_RUN_TESTS") == "1":
        return plan

    if not plan_has_edit_step(plan):
        return plan

    if plan_has_run_tests_step(plan):
        return plan

    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return plan

    last_edit_index = _find_last_edit_index(steps)
    if last_edit_index is None:
        return plan

    review_index = _find_review_index(steps)

    # Insert after the last edit, before the review (if any) or at
    # the end. ``insert_index`` is the position where the new step
    # will land in the *new* list.
    insert_index = last_edit_index + 1
    if review_index is not None and review_index >= insert_index:
        insert_index = review_index

    run_tests_step: dict[str, Any] = {
        "type": _RUN_TESTS_STEP_TYPE,
        "tool": _RUN_TESTS_TOOL,
        "description": "Run tests after edit (auto-injected)",
    }

    new_steps = list(steps)
    new_steps.insert(insert_index, run_tests_step)

    new_plan = dict(plan)
    new_plan["steps"] = new_steps

    logger.info(
        "🔍 [PLANNER_FLOW] Injected run_tests step at index %d "
        "(after last edit, before review=%s)",
        insert_index,
        review_index,
    )

    return new_plan


__all__ = ["inject_run_tests", "plan_has_run_tests_step"]
