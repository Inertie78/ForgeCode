# agents/orchestrator/executor/logger/_failure.py

"""Failure mode logging (review rejected, test failed)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from forgecode.core.logger import LoggerManager

from ._publish import _publish, safe_log

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus

logger = LoggerManager.get_logger(__name__)


def log_review_rejected(bus: "AgentEventBus | None" = None) -> None:
    """Log a review rejection and publish REVIEW_REJECTED.

    Args:
        bus: Optional AgentEventBus.
    """
    logger.warning("⚠️ [EXECUTOR] Review rejected ⚠️ → invoking DebuggerAgent")
    safe_log(
        "EXECUTOR_REVIEW_REJECTED",
        "[Executor] Review rejected, invoking DebuggerAgent",
    )
    _publish(bus, "review_rejected", "Executor", {})


def log_test_failed(bus: "AgentEventBus | None" = None) -> None:
    """Log a test failure and publish TEST_FAILED.

    Args:
        bus: Optional AgentEventBus.
    """
    logger.warning("⚠️ [EXECUTOR] Test failed ⚠️ → invoking DebuggerAgent")
    safe_log(
        "EXECUTOR_TEST_FAILED",
        "[Executor] Tests failed, invoking DebuggerAgent",
    )
    _publish(bus, "test_failed", "Executor", {})
