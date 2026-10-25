# agents/orchestrator/executor/logger/_plan.py

"""Plan lifecycle logging (start, finish, complete)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from forgecode.core.logger import LoggerManager

from ._publish import _publish, safe_json_dump, safe_log

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus

logger = LoggerManager.get_logger(__name__)


def log_start(
    count: int,
    plan: Any,
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log the start of a plan and publish PLAN_STARTED.

    Args:
        count: Number of steps in the plan.
        plan: The full plan (dict) — logged in debug mode.
        bus: Optional AgentEventBus.
    """
    logger.info(f"🔍 [EXECUTOR] Starting execution with {count} steps")
    logger.debug(
        "🔧 [EXECUTOR] Full plan received: %s",
        safe_json_dump(plan)[:500],
    )
    safe_log(
        "EXECUTOR_START",
        f"Executing plan with {count} steps",
        COUNT=count,
    )
    _publish(bus, "plan_started", "Executor", {"count": count})


def log_finish(bus: "AgentEventBus | None" = None) -> None:
    """Log the ``finish`` step and publish PLAN_COMPLETED (reason=finish).

    Args:
        bus: Optional AgentEventBus.
    """
    logger.info("🔍 [EXECUTOR] Finish step reached")
    safe_log(
        "EXECUTOR_FINISH",
        "Plan finished via 'finish' step",
    )
    _publish(bus, "plan_completed", "Executor", {"reason": "finish"})


def log_complete(
    result: Any,
    meta: dict[str, Any],
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log plan completion and publish PLAN_COMPLETED (reason=complete).

    Args:
        result: Final result (dict).
        meta: Final metadata (dict).
        bus: Optional AgentEventBus.
    """
    logger.info("🔍 [EXECUTOR] Plan execution completed")
    logger.debug(
        "🔧 [EXECUTOR] Final result: %s",
        safe_json_dump(result),
    )
    logger.debug(
        "🔧 [EXECUTOR] Final metadata: %s",
        safe_json_dump(meta),
    )
    safe_log(
        "EXECUTOR_COMPLETE",
        "Plan execution completed",
    )
    _publish(bus, "plan_completed", "Executor", {"reason": "complete"})
