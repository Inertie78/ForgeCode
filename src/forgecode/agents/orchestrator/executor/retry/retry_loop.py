# agents/orchestrator/executor/retry/retry_loop.py

"""
Boucle de retry du plan.

Responsabilité unique : exécuter un plan avec retry
lorsqu'un fix a été appliqué par le DebuggerAgent,
et vérifier que le fix est effectif avant de considérer
le plan comme réussi.

Publie les events STEP_STARTED / STEP_COMPLETED / STEP_FAILED
sur l'AgentEventBus (si fourni).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from forgecode.core.logger import LoggerManager

from ..logger import log_step, log_step_result
from ..step.executor import execute_step
from ..step.post_handler import handle_post_step
from ..step.preparer import prepare_step
from ..step.validator import validate_step
from ..constants import EDIT_STEP_TYPES
from .helpers import (
    handle_max_retries,
    make_run_controlled,
    prepare_next_attempt,
    resolve_max_retries,
)
from .step_outcomes import (
    handle_edit_outcome,
    handle_step_exception,
    handle_technical_error,
)
from .types import AttemptResult, StepOutcome
from .verification import verify_fix

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def run_plan_with_retry(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    exec_ctx: Any,
    steps: list[dict[str, Any]],
    snapshot: dict[str, bytes],
    bus: "AgentEventBus | None" = None,
) -> tuple[Any, dict[str, Any]]:
    """
    Exécute un plan avec retry et vérification des fixes.

    Args:
        orch: Orchestrateur
        dispatcher: StepDispatcher
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        steps: Liste des steps
        snapshot: Snapshot initial du workspace
        bus: AgentEventBus optionnel pour publier les events

    Returns:
        (result, meta)
    """
    max_retries = resolve_max_retries(exec_ctx)
    retry_number = 0
    result: Any = None

    while True:
        logger.info(
            "🔍 [EXECUTOR] Starting plan attempt %d/%d",
            retry_number + 1,
            max_retries + 1,
        )

        attempt = AttemptResult()

        # EXECUTE ALL STEPS
        for step in steps:
            step_outcome = await _execute_single_step(
                orch,
                dispatcher,
                ctx,
                step,
                exec_ctx,
                snapshot,
                bus=bus,
            )

            if step_outcome.is_terminal:
                return step_outcome.result, step_outcome.meta

            if step_outcome.retry_requested:
                attempt.retry_requested = True
                attempt.result = step_outcome.result
                attempt.successful = False
                result = step_outcome.result
                break

            result = step_outcome.result

        # NO RETRY → PLAN SUCCESSFUL
        if not attempt.retry_requested:
            attempt.successful = True
            return result, exec_ctx.meta

        # FIX VERIFICATION
        verification = await verify_fix(
            orch,
            dispatcher,
            ctx,
            exec_ctx,
            steps,
        )

        if verification.finished:
            return verification.result, exec_ctx.meta

        # RETRY LIMIT
        if retry_number >= max_retries:
            return handle_max_retries(result, exec_ctx)

        # NEXT ATTEMPT
        retry_number += 1
        prepare_next_attempt(retry_number, max_retries, exec_ctx)


# ---------------------------------------------------------------------------
# STEP EXECUTION
# ---------------------------------------------------------------------------

async def _execute_single_step(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    step: dict[str, Any],
    exec_ctx: Any,
    snapshot: dict[str, bytes],
    bus: "AgentEventBus | None" = None,
) -> StepOutcome:
    """
    Exécute un step individuel et retourne son outcome.

    Gère :
        - validation
        - préparation
        - logging STEP_STARTED (bus)
        - exécution + exception
        - logging STEP_COMPLETED / STEP_FAILED (bus)
        - échec edit
        - erreur technique
        - post-traitement
    """
    # VALIDATE
    invalid = validate_step(step, exec_ctx)

    if invalid is not None:
        return StepOutcome(
            result=invalid[0],
            is_terminal=True,
            meta=invalid[1],
        )

    # PREPARE
    step_type, tool_name = prepare_step(step, exec_ctx)

    # LOG STEP STARTED (bus)
    log_step(step_type, tool_name, step, bus=bus)

    # EXECUTE (avec gestion d'exception)
    try:
        result = await execute_step(
            orch,
            dispatcher,
            ctx,
            step,
            exec_ctx,
        )
    except Exception as exc:
        log_step_result(step_type, str(exc), bus=bus, success=False)
        return await handle_step_exception(
            exc,
            step_type,
            ctx,
            exec_ctx,
            snapshot,
        )

    # STORE RESULT
    ctx.last_result = result

    # Détecter succès/échec pour le bus
    success = _is_step_successful(result)
    log_step_result(step_type, result, bus=bus, success=success, step=step)

    # EDIT FAILURE → STOP IMMEDIATELY
    if step_type in EDIT_STEP_TYPES:
        edit_outcome = await handle_edit_outcome(
            result,
            ctx,
            exec_ctx,
            snapshot,
        )

        if edit_outcome is not None:
            return edit_outcome

    # TECHNICAL ERROR
    error_outcome = await handle_technical_error(
        result,
        orch,
        ctx,
        exec_ctx,
        snapshot,
    )

    if error_outcome is not None:
        return error_outcome

    # POST STEP
    handled = await handle_post_step(
        step_type,
        result,
        orch,
        ctx,
        exec_ctx,
        make_run_controlled(orch),
    )

    if handled is not None:
        return StepOutcome(
            result=handled[0],
            is_terminal=True,
            meta=handled[1],
        )

    return StepOutcome(result=result)


def _is_step_successful(result: Any) -> bool:
    """Détermine si un step a réussi (pour le bus)."""
    if result is None:
        return False
    if isinstance(result, dict):
        if result.get("success") is False:
            return False
        if result.get("error"):
            return False
    return True


# ---------------------------------------------------------------------------
# COMPAT - ré-export des helpers pour les imports externes / tests
# ---------------------------------------------------------------------------

_resolve_max_retries = resolve_max_retries
_handle_max_retries = handle_max_retries
_prepare_next_attempt = prepare_next_attempt


__all__ = ["run_plan_with_retry"]
