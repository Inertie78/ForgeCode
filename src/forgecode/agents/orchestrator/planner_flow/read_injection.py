# agents/orchestrator/planner_flow/read_injection.py

"""Inject ``read_file`` before any edit on an existing file.

This is the fix for the multi-turn accumulation bug: without
reading the current file content, ``write_file`` overwrites the
previous changes with the LLM's (incomplete) view of the file.

Design:
    - Pure function (no side effects beyond logging).
    - Idempotent: a ``read_file`` is injected once per path.
    - Doesn't touch the existing steps (only inserts new ones).

Scope of ``_EDIT_TOOLS``:
    Only tools whose semantics require the LLM to **see** the current
    file content before producing an edit. These are tools where the
    LLM generates a full file, an anchored search/replace, a patch, or
    an extraction — all of which can silently drop content the LLM
    forgot if it never saw the file.

    ``ast_edit`` is **intentionally excluded**. It is a deterministic
    AST-based tool (no LLM): injecting a ``read_file`` before it
    corrupts ``ctx.last_result``, causing the pipeline to apply the AST
    patch against the read content instead of the AST result — and the
    patch is silently lost after review. See the ``test_ast_*``
    regression suite for the guard.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Tools that MODIFY an existing file AND require the LLM to see the
# current content (search/replace, patch generation, extraction, etc.).
# The injected ``read_file`` feeds the LLM prompt so it produces a
# complete/anchored change instead of regenerating from memory.
#
# NOTE: ``ast_edit`` is intentionally NOT in this set. It is a
# deterministic tool (AST-based, no LLM). Injecting a ``read_file``
# before it corrupts ``ctx.last_result``: the pipeline then applies
# the AST patch against the read content instead of the AST result,
# and the patch is silently lost. See ``test_ast_*`` regression suite.
_EDIT_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "edit_file",
    "generate_patch_from_instructions",
    "extract_to_file",
    "auto_refactor",
})


def inject_reads_before_edits(
    plan: dict[str, Any],
) -> dict[str, Any]:
    """Inject ``read_file`` before any edit on an existing file.

    For each edit step targeting a path, insert a ``read_file`` step
    *before* it (once per path), so the LLM sees the current content
    and can preserve it when writing the new version.

    Idempotency:
        A ``read_file`` is inserted **at most once per path**, at the
        position of the **first** edit step for that path. Subsequent
        edit steps on the same path reuse the earlier read. This keeps
        the plan short and avoids redundant I/O.

    Args:
        plan: The plan dict, with a ``steps`` list. Other keys are
            preserved as-is.

    Returns:
        A **new** plan dict with injected ``read_file`` steps. The
        original ``plan`` is not mutated, and the ``steps`` list is
        rebuilt from scratch.

    Notes:
        - Steps that are not dicts (already normalized elsewhere) are
          passed through untouched.
        - Steps without a ``tool`` or ``path`` are ignored for injection
          purposes but still kept in the plan.
        - A log line is emitted only if at least one read was injected,
          so plans that don't touch files don't pollute the log.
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
