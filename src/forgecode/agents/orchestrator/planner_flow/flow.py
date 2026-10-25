# agents/orchestrator/planner_flow/flow.py

"""Planner flow with correction loop.

This module is the thin orchestrator for the planner flow. The
implementation is split into small modules:

    - ``plan_generation``   : generate a plan via the PlannerAgent
    - ``architect``         : trigger the ArchitectAgent for complex plans
    - ``read_injection``    : inject read_file before edits (accumulation fix)
    - ``review_injection``  : inject automatic review before finish
    - ``execution_result``  : interpret execution results
    - ``iteration``         : run a single iteration

Key invariant:
    Each message must see the CURRENT state of the files before
    modifying them. Otherwise, ``write_file`` will overwrite the
    previous changes (a classic multi-turn bug).
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from ..metadata import new_meta
from .constants import MAX_ITERATIONS
from .iteration import run_iteration
from .logging import log_template as _log

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# Max iterations
# ---------------------------------------------------------------------------


def _handle_max_iterations(meta: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Handle the max-iterations reached case.

    Args:
        meta: Planner metadata (mutated in place).

    Returns:
        (error_message, meta) tuple.
    """
    meta["timeline"].append(
        _log(
            "PLANNER_MAX_ITERS",
            "[Planner] Max iterations reached",
        )
    )

    return (
        "[ERROR] Too many correction iterations",
        meta,
    )


# ---------------------------------------------------------------------------
# Main planner flow
# ---------------------------------------------------------------------------


async def handle_planner_flow(
    orch: Any,
    ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """Run the planner flow with correction loop.

    Args:
        orch: Orchestrator instance.
        ctx: Agent context.

    Returns:
        (result, meta) tuple.
    """
    meta = new_meta()

    for iteration in range(1, MAX_ITERATIONS + 1):
        status, value = await run_iteration(orch, ctx, iteration, meta)

        if status == "retry":
            continue

        if value is None:
            meta["timeline"].append(
                "[Planner] Aucun résultat retourné par l'itération"
            )
            return ("[Planner] No result returned", meta)

        return value

    return _handle_max_iterations(meta)


__all__ = ["handle_planner_flow"]
