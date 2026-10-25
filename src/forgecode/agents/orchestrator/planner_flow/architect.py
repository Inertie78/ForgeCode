# agents/orchestrator/planner_flow/architect.py

"""ArchitectAgent trigger for complex plans.

The ArchitectAgent is invoked when the plan is considered "complex"
(more than ``ARCHITECT_COMPLEXITY_THRESHOLD`` steps). Its role is
to produce a more detailed architectural plan.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .logging import log_template as _log

logger = LoggerManager.get_logger(__name__)


# Threshold: number of steps above which the plan is "complex".
ARCHITECT_COMPLEXITY_THRESHOLD = 8


def plan_is_complex(plan: dict[str, Any]) -> bool:
    """Return True if the plan is complex enough to require the Architect.

    Criterion: number of steps > ``ARCHITECT_COMPLEXITY_THRESHOLD``.

    Args:
        plan: The plan dict (with ``steps`` list).

    Returns:
        True if the plan has more steps than the threshold.
    """
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return len(steps) > ARCHITECT_COMPLEXITY_THRESHOLD


async def maybe_run_architect(
    orch: Any,
    ctx: Any,
    plan: dict[str, Any],
    meta: dict[str, Any],
) -> None:
    """Run the ArchitectAgent if the plan is complex and not already run.

    Args:
        orch: Orchestrator instance.
        ctx: Agent context (mutated in place).
        plan: The plan dict.
        meta: Planner metadata (mutated in place).
    """
    # Already run? Don't run again.
    if ctx.metadata.get("architect_plan"):
        return

    if not plan_is_complex(plan):
        return

    architect = getattr(orch, "architect", None)
    if architect is None:
        logger.warning(
            "⚠️ [PLANNER_FLOW] Architect unavailable for complex plan"
        )
        return

    meta["timeline"].append(
        _log(
            "PLANNER_ARCHITECT_TRIGGER",
            f"[PlannerFlow] Plan complexe ({len(plan.get('steps', []))} steps) "
            "→ appel ArchitectAgent",
        )
    )

    try:
        arch_plan = await architect.run(ctx)
        if isinstance(arch_plan, dict):
            ctx.metadata["architect_plan"] = arch_plan
            meta["architect_used"] = True
            logger.info(
                "🔍 [PLANNER_FLOW] Architect plan generated"
            )
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "💥 [PLANNER_FLOW] ArchitectAgent failed: %s", exc
        )


__all__ = [
    "ARCHITECT_COMPLEXITY_THRESHOLD",
    "maybe_run_architect",
    "plan_is_complex",
]
