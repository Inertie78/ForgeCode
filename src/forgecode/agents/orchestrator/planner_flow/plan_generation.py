# agents/orchestrator/planner_flow/plan_generation.py

"""Plan generation via the PlannerAgent.

Responsibility: invoke the PlannerAgent and validate the result.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .logging import log_template as _log
from .plan_validation import invalid_plan_meta

logger = LoggerManager.get_logger(__name__)


async def generate_plan(
    orch: Any,
    ctx: Any,
    iteration: int,
    meta: dict[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Generate a plan via the PlannerAgent.

    Args:
        orch: Orchestrator instance.
        ctx: Agent context.
        iteration: Current iteration number (1-indexed).
        meta: Planner metadata (mutated in place).

    Returns:
        (plan, error_meta) tuple. If the plan is valid, ``error_meta``
        is None. Otherwise, ``plan`` is None and ``error_meta`` is a
        diagnostic dict.
    """
    meta["timeline"].append(
        _log(
            "PLANNER_GENERATE_PLAN",
            f"[Planner] Génération du plan (iteration {iteration})",
            ITER=iteration,
        )
    )

    planner_agent = (
        orch.planner
        or orch.agent_factory.create_planner()
    )

    logger.debug(
        "🔧 BEFORE planner.run: _failure_history = %s",
        orch._failure_history,
    )
    plan = await planner_agent.run(ctx)
    logger.debug(
        "🔧 AFTER planner.run: _failure_history = %s",
        orch._failure_history,
    )

    if isinstance(plan, dict):
        return plan, None

    return None, invalid_plan_meta("[Planner] Plan non structuré")


__all__ = ["generate_plan"]
