# agents/orchestrator/planner_flow/execution_result.py

"""Interpret execution results (review, debugger, tests).

Priority of states:
    1. tests failed
    2. review rejected
    3. debugger requested a fix
    4. review approved
    5. continue

A test failure is always prioritized over an approved review: the
PlannerFlow can never declare a plan approved if tests fail.
"""

from __future__ import annotations

from typing import Any

from .logging import log_template as _log


# ---------------------------------------------------------------------------
# REVIEW HANDLER
# ---------------------------------------------------------------------------


def handle_review(
    review_result: dict[str, Any] | None,
    ctx: Any,
    meta: dict[str, Any],
) -> str | None:
    """Handle the reviewer result.

    Args:
        review_result: Reviewer output (or None).
        ctx: Agent context (mutated in place).
        meta: Planner metadata (mutated in place).

    Returns:
        "approved" or "review_rejected", or None if no review result.
    """
    if not review_result:
        return None

    if review_result.get("approve", False):
        meta["timeline"].append(
            _log(
                "PLANNER_REVIEW_APPROVED",
                "[PlannerFlow] Review approved → end",
            )
        )
        return "approved"

    meta["timeline"].append(
        _log(
            "PLANNER_REVIEW_REJECTED",
            "[PlannerFlow] Review rejected → new plan required",
        )
    )

    ctx.data["review_issues"] = review_result.get("issues", [])

    return "review_rejected"


# ---------------------------------------------------------------------------
# DEBUGGER HANDLER
# ---------------------------------------------------------------------------


def handle_debug(
    debug_result: dict[str, Any] | None,
    ctx: Any,
    meta: dict[str, Any],
) -> str | None:
    """Handle the debugger result.

    Args:
        debug_result: Debugger output (or None).
        ctx: Agent context (mutated in place).
        meta: Planner metadata (mutated in place).

    Returns:
        "fix_required" if a fix is requested, None otherwise.
    """
    if not debug_result:
        return None

    if not debug_result.get("fix_required", False):
        return None

    ctx.data["debug_fix"] = debug_result.get("suggested_fix")

    meta["timeline"].append(
        _log(
            "PLANNER_DEBUG_FIX",
            "[PlannerFlow] Debugger fix → new plan required",
        )
    )

    return "fix_required"


# ---------------------------------------------------------------------------
# MAIN HANDLER
# ---------------------------------------------------------------------------


def handle_execution_result(
    result: Any,
    meta_exec: dict[str, Any],
    ctx: Any,
    meta: dict[str, Any],
) -> tuple[str, Any]:
    """Interpret the execution result.

    Args:
        result: Execution result.
        meta_exec: Execution metadata.
        ctx: Agent context (mutated in place).
        meta: Planner metadata (mutated in place).

    Returns:
        (status, result) tuple. Status is one of:
            - "rejected" (test failure)
            - "review_rejected" (review rejection)
            - "fix_required" (debugger requested a fix)
            - "approved" (review approved)
            - "continue" (no terminal state)
    """
    # 1. TEST FAILURE (highest priority)
    if meta_exec.get("test_failed", False):
        meta["timeline"].append(
            _log(
                "PLANNER_TEST_FAILED",
                "[PlannerFlow] Tests failed → new plan required",
            )
        )
        return "rejected", None

    # 2. REVIEW
    review_status = handle_review(
        meta_exec.get("review_result"),
        ctx,
        meta,
    )
    if review_status is not None:
        return review_status, result

    # 3. DEBUGGER
    debug_status = handle_debug(
        meta_exec.get("debug_result"),
        ctx,
        meta,
    )
    if debug_status is not None:
        return debug_status, result

    # 4. CONTINUE
    return "continue", result


# ---------------------------------------------------------------------------
# DIFF EXTRACTION
# ---------------------------------------------------------------------------


def extract_diff(meta_exec: dict[str, Any]) -> str:
    """Extract the unified diff from execution metadata.

    Mirrors the fallback in ``executor/logger/_path.py`` (``diff`` then
    ``patch``), so the semantic evaluator sees the same diff the logger
    records. Returns ``""`` when neither key is present — a non-editing
    step (analysis, search, read, execute) legitimately produces no diff
    (journal bloc 32 D15).

    Args:
        meta_exec: Execution metadata.

    Returns:
        The unified diff, or ``""`` if absent.
    """
    diff = meta_exec.get("diff") or meta_exec.get("patch") or ""
    return diff if isinstance(diff, str) else ""


__all__ = [
    "extract_diff",
    "handle_debug",
    "handle_execution_result",
    "handle_review",
]
