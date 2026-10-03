# agents/orchestrator/executor/retry/step_outcomes.py

"""Gestion des outcomes d'un step : exception, edit failure, erreur technique."""

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import (
    META_ERRORS_DETECTED_KEY,
    META_LAST_ERROR_KEY,
    META_ROLLBACK_KEY,
)
from ..debugger.error_runner import run_debugger_after_error
from ..errors.edit_error_detector import edit_has_failed
from ..errors.execution_error_detector import result_has_execution_error
from ..failure.edit_failure import handle_edit_failure
from ..snapshot.rollbacker import rollback_workspace
from .constants import STEP_TYPE_EDIT
from .helpers import make_run_controlled
from .types import StepOutcome

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# STEP EXCEPTION
# ---------------------------------------------------------------------------

async def handle_step_exception(
    exc: Exception,
    step_type: str,
    ctx: Any,
    exec_ctx: Any,
    snapshot: dict[str, bytes],
) -> StepOutcome:
    """Gère une exception lors de l'exécution d'un step."""
    logger.exception(
        "💥 [EXECUTOR] Exception while executing step %s",
        step_type,
    )

    error_result = {
        "success": False,
        "error": str(exc),
        "error_type": "executor_exception",
        "exception": type(exc).__name__,
    }

    ctx.last_result = json.dumps(
        error_result,
        ensure_ascii=False,
        default=str,
    )

    # EDIT EXCEPTION → STOP IMMEDIATELY
    if step_type == STEP_TYPE_EDIT:
        logger.error("🚨 [EXECUTOR] Edit raised an exception")

        output, meta = await handle_edit_failure(
            result=error_result,
            ctx=ctx,
            exec_ctx=exec_ctx,
            snapshot=snapshot,
        )

        return StepOutcome(
            result=output,
            is_terminal=True,
            meta=meta,
        )

    if not result_has_execution_error(error_result):
        return StepOutcome(
            result=error_result,
            is_terminal=True,
            meta=exec_ctx.meta,
        )

    exec_ctx.meta[META_LAST_ERROR_KEY] = str(error_result)
    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = (
        int(exec_ctx.meta.get(META_ERRORS_DETECTED_KEY, 0)) + 1
    )

    rollback_ok = rollback_workspace(snapshot, ctx)
    exec_ctx.meta[META_ROLLBACK_KEY] = rollback_ok

    output, meta = await run_debugger_after_error(
        orch=None,  # sera passé via closure
        ctx=ctx,
        exec_ctx=exec_ctx,
        run_controlled=make_run_controlled(None),
    )

    return StepOutcome(
        result=output,
        retry_requested=True,
        meta=meta,
    )


# ---------------------------------------------------------------------------
# EDIT OUTCOME
# ---------------------------------------------------------------------------

async def handle_edit_outcome(
    result: Any,
    ctx: Any,
    exec_ctx: Any,
    snapshot: dict[str, bytes],
) -> StepOutcome | None:
    """
    Vérifie si un edit a échoué.

    Returns:
        StepOutcome si échec (terminal)
        None si succès
    """
    if not edit_has_failed(result):
        logger.info("🔍 [EXECUTOR] Edit accepted")
        exec_ctx.meta["edit_failed"] = False
        exec_ctx.meta["edit_result"] = result
        return None

    logger.error("🚨 [EXECUTOR] Edit failed")
    logger.error("🚨 [EXECUTOR] Result: %r", result)
    logger.error(
        "🚨 [EXECUTOR] Stopping execution "
        "before review/debugger/retry"
    )

    output, meta = await handle_edit_failure(
        result=result,
        ctx=ctx,
        exec_ctx=exec_ctx,
        snapshot=snapshot,
    )

    return StepOutcome(
        result=output,
        is_terminal=True,
        meta=meta,
    )


# ---------------------------------------------------------------------------
# TECHNICAL ERROR
# ---------------------------------------------------------------------------

async def handle_technical_error(
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    snapshot: dict[str, bytes],
) -> StepOutcome | None:
    """
    Gère une erreur technique (hors edit).

    Returns:
        StepOutcome si erreur (retry)
        None si pas d'erreur
    """
    if not result_has_execution_error(result):
        return None

    logger.warning(
        "⚠️ [EXECUTOR] Execution error detected: %r",
        result,
    )

    exec_ctx.meta[META_LAST_ERROR_KEY] = str(result)

    ctx.last_result = json.dumps(
        result,
        ensure_ascii=False,
        default=str,
    )

    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = (
        int(exec_ctx.meta.get(META_ERRORS_DETECTED_KEY, 0)) + 1
    )

    rollback_ok = rollback_workspace(snapshot, ctx)
    exec_ctx.meta[META_ROLLBACK_KEY] = rollback_ok

    if rollback_ok:
        logger.info(
            "🔍 [EXECUTOR] Rollback successful "
            "after execution error"
        )
    else:
        logger.error(
            "🚨 [EXECUTOR] Workspace rollback "
            "was not completely successful"
        )

    output, meta = await run_debugger_after_error(
        orch,
        ctx,
        exec_ctx,
        make_run_controlled(orch),
    )

    return StepOutcome(
        result=output,
        retry_requested=True,
        meta=meta,
    )


__all__ = [
    "handle_step_exception",
    "handle_edit_outcome",
    "handle_technical_error",
]
