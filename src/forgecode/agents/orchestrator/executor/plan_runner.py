# agents/orchestrator/executor/plan_runner.py

"""
Point d'entrée de l'executor.

Responsabilité unique : valider le plan, initialiser
l'ExecutionContext, prendre le snapshot initial,
et déléguer au retry loop.
"""

from __future__ import annotations

from typing import Any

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


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_plan(
    orch: Any,
    plan: Any,
    ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """
    Exécute un plan d'orchestration.

    Règles importantes :
        - un edit qui échoue ARRÊTE immédiatement le plan
        - aucun review après un edit échoué
        - aucun debugger après un edit échoué
        - aucun retry automatique après un edit échoué
        - rollback avant l'arrêt
        - les erreurs techniques des autres steps peuvent
          encore utiliser le mécanisme debugger/retry existant

    Args:
        orch: Orchestrateur
        plan: Plan à exécuter
        ctx: Contexte de l'agent

    Returns:
        (result, meta)
    """
    # ------------------------------------------------------
    # CONTEXT
    # ------------------------------------------------------

    exec_ctx = ExecutionContext(orch)
    exec_ctx.plan = plan

    # ------------------------------------------------------
    # INVALID PLAN
    # ------------------------------------------------------

    if not isinstance(plan, dict):
        return _handle_invalid_plan(plan, exec_ctx)

    # ------------------------------------------------------
    # STEPS
    # ------------------------------------------------------

    steps = plan.get("steps") or []

    if not isinstance(steps, list):
        return _handle_invalid_steps(steps, exec_ctx)

    # ------------------------------------------------------
    # DISPATCHER
    # ------------------------------------------------------

    from ..step_dispatcher import StepDispatcher    # ✅
    dispatcher = StepDispatcher()

    # ------------------------------------------------------
    # INITIAL SNAPSHOT
    # ------------------------------------------------------

    snapshot = snapshot_workspace(ctx)

    # ------------------------------------------------------
    # DEFAULT METADATA
    # ------------------------------------------------------

    _initialize_metadata(exec_ctx)

    # ------------------------------------------------------
    # LOG START
    # ------------------------------------------------------

    log_start(len(steps), plan)

    # ------------------------------------------------------
    # RETRY LOOP
    # ------------------------------------------------------

    try:
        result, meta = await run_plan_with_retry(
            orch,
            dispatcher,
            ctx,
            exec_ctx,
            steps,
            snapshot,
        )

    except Exception:
        logger.exception(
            "💥 [EXECUTOR] Fatal error in retry loop"
        )

        # Rollback de sécurité
        rollback_ok = rollback_workspace(snapshot, ctx)
        exec_ctx.meta[META_ROLLBACK_KEY] = rollback_ok

        raise

    # ------------------------------------------------------
    # FINAL ROLLBACK CHECK
    # ------------------------------------------------------
    #
    # Le retry_loop retourne toujours un résultat final.
    # On vérifie si le plan a été marqué comme réussi
    # via les flags de vérification.
    # ------------------------------------------------------

    plan_successful = _is_plan_successful(meta, result)

    if not plan_successful:
        logger.warning(
            "⚠️ [EXECUTOR] Plan failed - rolling back workspace"
        )
        rollback_ok = rollback_workspace(snapshot, ctx)
        meta[META_ROLLBACK_KEY] = rollback_ok

        if rollback_ok:
            logger.info(
                "🔍 [EXECUTOR] Workspace rollback completed: success=True"
            )
        else:
            logger.error(
                "🚨 [EXECUTOR] Workspace rollback FAILED"
            )
    else:
        logger.info(
            "🔍 [EXECUTOR] Plan successful - keeping workspace changes"
        )

    log_complete(result, meta)

    return result, meta


# ---------------------------------------------------------------------------
# HELPERS - INVALID INPUT
# ---------------------------------------------------------------------------

def _handle_invalid_plan(
    plan: Any,
    exec_ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """Gère un plan invalide."""
    logger.error(
        "🚨 [EXECUTOR] Invalid plan: expected dict, got %s",
        type(plan).__name__,
    )

    exec_ctx.meta[META_TIMELINE_KEY].append(
        "[Error] Invalid plan format"
    )
    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = 1
    exec_ctx.meta[META_ROLLBACK_KEY] = False
    exec_ctx.meta[META_DEBUGGER_INVOKED_KEY] = False
    exec_ctx.meta[META_DEBUGGER_FIX_APPLIED_KEY] = False
    exec_ctx.meta[META_RETRY_COUNT_KEY] = 0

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
) -> tuple[Any, dict[str, Any]]:
    """Gère des steps invalides."""
    logger.error(
        "🚨 [EXECUTOR] Invalid steps: expected list, got %s",
        type(steps).__name__,
    )

    exec_ctx.meta[META_TIMELINE_KEY].append(
        "[Error] Invalid steps format"
    )
    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = 1
    exec_ctx.meta[META_ROLLBACK_KEY] = False
    exec_ctx.meta[META_DEBUGGER_INVOKED_KEY] = False
    exec_ctx.meta[META_DEBUGGER_FIX_APPLIED_KEY] = False
    exec_ctx.meta[META_RETRY_COUNT_KEY] = 0

    result = {
        "success": False,
        "error": "Invalid steps format",
        "error_type": ERROR_TYPE_INVALID_STEPS,
        "execution_stopped": True,
    }

    return result, exec_ctx.meta


# ---------------------------------------------------------------------------
# HELPERS - METADATA
# ---------------------------------------------------------------------------

def _initialize_metadata(exec_ctx: Any) -> None:
    """Initialise les métadonnées par défaut."""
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


# ---------------------------------------------------------------------------
# HELPERS - PLAN SUCCESS
# ---------------------------------------------------------------------------

def _is_plan_successful(
    meta: dict[str, Any],
    result: Any,
) -> bool:
    """
    Détermine si le plan a réussi.

    Un plan est considéré comme réussi si :
        - le fix a été appliqué et vérifié
        - OU le résultat final est un succès
        - ET aucun échec terminal n'est présent
    """
    # Fix appliqué et vérifié
    if meta.get(META_FIX_APPLIED_AND_VERIFIED_KEY):
        return True

    # Échecs terminaux
    if meta.get(META_EDIT_FAILED_KEY):
        return False

    if meta.get(META_FIX_VERIFICATION_FAILED_KEY):
        return False

    # Vérifier le résultat final
    if isinstance(result, dict):
        if result.get("execution_stopped"):
            return False

        if result.get("success") is False:
            return False

    return True
