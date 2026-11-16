# agents/orchestrator/executor/plan_runner.py

"""
Point d'entrée de l'executor.

Responsabilité unique : valider le plan, initialiser
l'ExecutionContext, prendre le snapshot initial,
et déléguer au retry loop.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from forgecode.core.logger import LoggerManager

from .constants import (
    ERROR_TYPE_INVALID_PLAN,
    ERROR_TYPE_INVALID_STEPS,
    META_DEBUGGER_FIX_APPLIED_KEY,
    META_DEBUGGER_INVOKED_KEY,
    META_DEBUG_RESULT_KEY,
    META_EDIT_FAILED_KEY,
    META_EDIT_RESULT_KEY,
    META_ERRORS_DETECTED_KEY,
    META_FIX_APPLIED_AND_SKIPPED_KEY,
    META_FIX_APPLIED_AND_VERIFIED_KEY,
    META_FIX_VERIFICATION_FAILED_KEY,
    META_MAX_RETRIES_KEY,
    META_RETRY_COUNT_KEY,
    META_ROLLBACK_KEY,
    META_TEST_FAILED_KEY,
    META_TEST_RESULT_KEY,
    META_TIMELINE_KEY,
    DEFAULT_MAX_RETRIES,
)
from ..execution_context import ExecutionContext
from .logger import log_complete, log_start
from .retry.retry_loop import run_plan_with_retry
from .snapshot.rollbacker import rollback_workspace
from .snapshot.snapshotter import snapshot_workspace

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_plan(
    orch: Any,
    plan: Any,
    ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """..."""
    exec_ctx = ExecutionContext(orch)
    exec_ctx.plan = plan

    # Extraire le bus une seule fois (None si absent → backward compat)
    bus: "AgentEventBus | None" = getattr(orch, "event_bus", None)

    # INVALID PLAN
    if not isinstance(plan, dict):
        return _handle_invalid_plan(plan, exec_ctx, bus)

    # STEPS
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return _handle_invalid_steps(steps, exec_ctx, bus)

    # DISPATCHER
    from ..step_dispatcher import StepDispatcher
    dispatcher = StepDispatcher()

    # INITIAL SNAPSHOT
    snapshot = snapshot_workspace(ctx)

    # DEFAULT METADATA
    _initialize_metadata(exec_ctx)

    # LOG START (avec bus)
    log_start(len(steps), plan, bus=bus)

    # RETRY LOOP (transmet le bus)
    try:
        result, meta = await run_plan_with_retry(
            orch,
            dispatcher,
            ctx,
            exec_ctx,
            steps,
            snapshot,
            bus=bus,
        )
    except Exception:
        logger.exception("💥 [EXECUTOR] Fatal error in retry loop")
        rollback_ok = rollback_workspace(snapshot, ctx)
        exec_ctx.meta[META_ROLLBACK_KEY] = rollback_ok
        raise

    # FINAL ROLLBACK CHECK
    plan_successful = _is_plan_successful(meta, result)

    if not plan_successful:
        logger.warning("⚠️ [EXECUTOR] Plan failed - rolling back workspace")
        rollback_ok = rollback_workspace(snapshot, ctx)
        meta[META_ROLLBACK_KEY] = rollback_ok

        # NEW: propagate execution_stopped so callers (planner_flow)
        # can distinguish a rolled-back plan from a successful one.
        if isinstance(result, dict):
            result["execution_stopped"] = True

        if rollback_ok:
            logger.info("🔍 [EXECUTOR] Workspace rollback completed: success=True")
        else:
            logger.error("🚨 [EXECUTOR] Workspace rollback FAILED")
    else:
        logger.info("🔍 [EXECUTOR] Plan successful - keeping workspace changes")

    log_complete(result, meta, bus=bus)

    return result, meta


# ---------------------------------------------------------------------------
# HELPERS — INVALID INPUT
# ---------------------------------------------------------------------------

def _handle_invalid_plan(
    plan: Any,
    exec_ctx: Any,
    bus: "AgentEventBus | None" = None,
) -> tuple[Any, dict[str, Any]]:
    logger.error(
        "🚨 [EXECUTOR] Invalid plan: expected dict, got %s",
        type(plan).__name__,
    )
    exec_ctx.meta[META_TIMELINE_KEY].append("[Error] Invalid plan format")
    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = 1
    exec_ctx.meta[META_ROLLBACK_KEY] = False
    exec_ctx.meta[META_DEBUGGER_INVOKED_KEY] = False
    exec_ctx.meta[META_DEBUGGER_FIX_APPLIED_KEY] = False
    exec_ctx.meta[META_RETRY_COUNT_KEY] = 0

    _publish_failure(bus, "Invalid plan format")

    result = {
        "success": False,
        "error": "Invalid plan format",
        "error_type": ERROR_TYPE_INVALID_PLAN,
        "execution_stopped": True,
    }
    return result, exec_ctx.meta


def _handle_invalid_steps(
    steps: Any,
    exec_ctx: Any,
    bus: "AgentEventBus | None" = None,
) -> tuple[Any, dict[str, Any]]:
    logger.error(
        "🚨 [EXECUTOR] Invalid steps: expected list, got %s",
        type(steps).__name__,
    )
    exec_ctx.meta[META_TIMELINE_KEY].append("[Error] Invalid steps format")
    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = 1
    exec_ctx.meta[META_ROLLBACK_KEY] = False
    exec_ctx.meta[META_DEBUGGER_INVOKED_KEY] = False
    exec_ctx.meta[META_DEBUGGER_FIX_APPLIED_KEY] = False
    exec_ctx.meta[META_RETRY_COUNT_KEY] = 0

    _publish_failure(bus, "Invalid steps format")

    result = {
        "success": False,
        "error": "Invalid steps format",
        "error_type": ERROR_TYPE_INVALID_STEPS,
        "execution_stopped": True,
    }
    return result, exec_ctx.meta


def _publish_failure(bus: "AgentEventBus | None", error: str) -> None:
    """Publie PLAN_FAILED sur le bus (si présent)."""
    if bus is None:
        return
    try:
        from forgecode.agents.orchestrator.events.bus import (
            AgentEvent,
            EventKind,
        )
        bus.publish_nowait(AgentEvent(
            kind=EventKind.PLAN_FAILED,
            agent="Executor",
            data={"error": error},
        ))
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# HELPERS — METADATA & SUCCESS
# ---------------------------------------------------------------------------

def _initialize_metadata(exec_ctx: Any) -> None:
    defaults = {
        META_FIX_APPLIED_AND_SKIPPED_KEY: False,
        META_FIX_APPLIED_AND_VERIFIED_KEY: False,
        META_FIX_VERIFICATION_FAILED_KEY: False,
        META_ROLLBACK_KEY: False,
        META_ERRORS_DETECTED_KEY: 0,
        META_DEBUGGER_INVOKED_KEY: False,
        META_DEBUGGER_FIX_APPLIED_KEY: False,
        META_DEBUG_RESULT_KEY: None,
        META_TEST_FAILED_KEY: False,
        META_TEST_RESULT_KEY: None,
        META_EDIT_FAILED_KEY: False,
        META_EDIT_RESULT_KEY: None,
        META_RETRY_COUNT_KEY: 0,
        META_MAX_RETRIES_KEY: DEFAULT_MAX_RETRIES,
    }
    for key, value in defaults.items():
        exec_ctx.meta.setdefault(key, value)


def _is_plan_successful(
    meta: dict[str, Any],
    result: Any,
) -> bool:
    if meta.get(META_FIX_APPLIED_AND_VERIFIED_KEY):
        return True
    if meta.get(META_EDIT_FAILED_KEY):
        return False
    if meta.get(META_FIX_VERIFICATION_FAILED_KEY):
        return False
    # NEW: reviewer rejection = plan failed
    review_result = meta.get("review_result")
    if isinstance(review_result, dict) and not review_result.get("approve", True):
        return False
    if isinstance(result, dict):
        if result.get("execution_stopped"):
            return False
        if result.get("success") is False:
            return False
    return True
