# agents/orchestrator/planner_flow/read_injection.py

"""Inject ``read_file`` before any edit on an existing file.

This is the fix for the multi-turn accumulation bug: without
reading the current file content, ``write_file`` overwrites the
previous changes with the LLM's (incomplete) view of the file.

Design:
    - Pure function (no side effects beyond logging).
    - Idempotent: a ``read_file`` is injected once per path.
    - Doesn't touch the existing steps (only inserts new ones).
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Tools that MODIFY an existing file (need a prior read_file).
_EDIT_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "edit_file",
    "generate_patch_from_instructions",
    "extract_to_file",
    "auto_refactor",
    "ast_edit",
})


def inject_reads_before_edits(
    plan: dict[str, Any],
) -> dict[str, Any]:
    """Inject ``read_file`` before any edit on an existing file.

    For each edit step targeting a path, insert a ``read_file`` step
    *before* it (once per path), so the LLM sees the current content
    and can preserve it when writing the new version.

    Args:
        plan: The plan dict (with ``steps`` list).

    Returns:
        A new plan dict with injected ``read_file`` steps.
        The original plan is not mutated.
    """
    steps = plan.get("steps")
    if not isinstance(steps, list):
        return plan

    new_steps: list[dict[str, Any]] = []
    seen_reads: set[str] = set()
    injected = 0

    for step in steps:
        if not isinstance(step, dict):
            new_steps.append(step)
            continue

        tool = step.get("tool")
        path = step.get("path")

        # Inject read_file before the first edit on this path
        if tool in _EDIT_TOOLS and isinstance(path, str) and path:
            if path not in seen_reads:
                new_steps.append({
                    "type": "read",
                    "tool": "read_file",
                    "path": path,
                    "skip_review": True,
                })
                seen_reads.add(path)
                injected += 1

        new_steps.append(step)

    if injected:
        logger.info(
            "🔍 [PLANNER_FLOW] Injected %d read_file step(s) "
            "before edit steps (accumulation fix)",
            injected,
        )

    new_plan = dict(plan)
    new_plan["steps"] = new_steps
    return new_plan


__all__ = ["inject_reads_before_edits"]
