# agents/orchestrator/executor/logger/_plan.py

"""Plan lifecycle logging (start, finish, complete).

Both ``log_finish`` and ``log_complete`` may run on the same plan: the
first publishes ``plan_completed``, the second is a no-op. The
"published" flag lives in the plan's ``meta`` dict, which the executor
creates fresh for each plan — never reuse a ``meta`` across plans.

When ``meta`` is ``None`` (legacy callers), the function falls back to
the pre-flag behaviour: it publishes on every call. Callers that can
pass ``meta`` should do so to benefit from the single-publish guarantee.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from forgecode.core.logger import LoggerManager

from ._publish import _publish, safe_json_dump, safe_log

from forgecode.agents.orchestrator.meta_keys import (
    META_PLAN_COMPLETED_PUBLISHED,
)

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus

logger = LoggerManager.get_logger(__name__)

def _publish_plan_completed_once(
    bus: "AgentEventBus | None",
    meta: dict[str, Any] | None,
    reason: str,
) -> None:
    """Publish ``plan_completed`` at most once per plan.

    Args:
        bus: Optional event bus. ``None`` means "no event published"
            (typical in unit tests); the situation is logged at debug
            level, not warning, to avoid polluting test output.
        meta: Plan metadata. When provided, it carries the
            ``plan_completed_published`` flag. When ``None``, the
            function cannot deduplicate and publishes on every call.
        reason: ``"finish"`` or ``"complete"`` — the first caller wins.
    """
    if meta is None:
        if bus is None:
            logger.debug(
                "plan_completed (reason=%s) with bus=None — no event published",
                reason,
            )
            return
        _publish(bus, "plan_completed", "Executor", {"reason": reason})
        return

    if meta.get(META_PLAN_COMPLETED_PUBLISHED):
        logger.debug(
            "plan_completed (reason=%s) skipped: already published",
            reason,
        )
        return

    meta[META_PLAN_COMPLETED_PUBLISHED] = True

    if bus is None:
        logger.debug(
            "plan_completed (reason=%s) with bus=None — no event published",
            reason,
        )
        return

    _publish(bus, "plan_completed", "Executor", {"reason": reason})


def log_start(
    count: int,
    plan: Any,
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log the start of a plan and publish ``plan_started``."""
    logger.info("🔍 [EXECUTOR] Starting execution with %d steps", count)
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


def log_finish(
    bus: "AgentEventBus | None" = None,
    meta: dict[str, Any] | None = None,
) -> None:
    """Log the ``finish`` step and publish ``plan_completed`` (reason=finish).

    Args:
        bus: Optional event bus.
        meta: Plan metadata (carries the single-publish flag).
    """
    logger.info("🔍 [EXECUTOR] Finish step reached")
    safe_log(
        "EXECUTOR_FINISH",
        "Plan finished via 'finish' step",
    )
    _publish_plan_completed_once(bus, meta, "finish")


def log_complete(
    result: Any,
    meta: dict[str, Any],
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log plan completion and publish ``plan_completed`` (reason=complete).

    Args:
        result: Final result (dict).
        meta: Final metadata (carries the single-publish flag).
        bus: Optional event bus.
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
    _publish_plan_completed_once(bus, meta, "complete")
