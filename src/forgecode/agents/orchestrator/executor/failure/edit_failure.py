# agents/orchestrator/executor/failure/edit_failure.py

"""
Gestion d'un échec d'édition.

Responsabilité unique : traiter un échec d'étape 'edit'.

Règle importante :

    edit échoué
        ↓
    rollback
        ↓
    arrêt immédiat du plan

Aucun :
    - review
    - debugger
    - retry automatique
    - step suivant

L'objectif est d'éviter la boucle :

    edit
    -> patch failed
    -> review
    -> debugger
    -> planner
    -> même edit
    -> patch failed
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import ToolResult

from ..constants import (
    ERROR_TYPE_EDIT_FAILED,
    META_EDIT_FAILED_KEY,
    META_EDIT_RESULT_KEY,
    META_ERRORS_DETECTED_KEY,
    META_LAST_ERROR_KEY,
    META_ROLLBACK_KEY,
    META_TIMELINE_KEY,
)
from ..snapshot.rollbacker import rollback_workspace


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

DEFAULT_EDIT_ERROR_MESSAGE: str = "Edit step failed"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def handle_edit_failure(
    result: Any,
    ctx: Any,
    exec_ctx: Any,
    snapshot: dict[str, bytes],
) -> tuple[Any, dict[str, Any]]:
    """
    Traite un échec d'une étape 'edit'.

    Pipeline :
        1. enregistrer l'échec dans meta
        2. rollback du workspace
        3. normaliser le résultat
        4. forcer success=False + execution_stopped=True
        5. retourner (result, meta)

    Args:
        result: Résultat de l'échec
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        snapshot: Snapshot initial du workspace

    Returns:
        (output, exec_ctx.meta)
    """
    logger.error(
        "🚨 [EXECUTOR] Edit step failed: %r",
        result,
    )

    _record_failure(result, exec_ctx)

    rollback_ok = _perform_rollback(
        snapshot,
        ctx,
        exec_ctx,
    )

    output = _normalize_result(result, rollback_ok)

    _update_context(output, ctx)

    _log_stop()

    return output, exec_ctx.meta


# ---------------------------------------------------------------------------
# HELPERS - RECORD
# ---------------------------------------------------------------------------

def _record_failure(
    result: Any,
    exec_ctx: Any,
) -> None:
    """Enregistre l'échec dans les métadonnées."""
    exec_ctx.meta[META_EDIT_FAILED_KEY] = True
    exec_ctx.meta[META_EDIT_RESULT_KEY] = result
    exec_ctx.meta[META_LAST_ERROR_KEY] = str(result)

    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = (
        int(
            exec_ctx.meta.get(
                META_ERRORS_DETECTED_KEY,
                0,
            )
        )
        + 1
    )

    exec_ctx.meta.setdefault(
        META_TIMELINE_KEY,
        [],
    ).append(
        "[Error] Edit step failed"
    )


# ---------------------------------------------------------------------------
# HELPERS - ROLLBACK
# ---------------------------------------------------------------------------

def _perform_rollback(
    snapshot: dict[str, bytes],
    ctx: Any,
    exec_ctx: Any,
) -> bool:
    """
    Effectue le rollback du workspace.

    Returns:
        True si succès, False sinon
    """
    rollback_ok = rollback_workspace(
        snapshot,
        ctx,
    )

    exec_ctx.meta[META_ROLLBACK_KEY] = rollback_ok

    if rollback_ok:
        logger.info(
            "🔍 [EXECUTOR] Edit failure rollback successful"
        )
    else:
        logger.error(
            "🚨 [EXECUTOR] Edit failure rollback FAILED"
        )

    return rollback_ok


# ---------------------------------------------------------------------------
# HELPERS - NORMALIZE
# ---------------------------------------------------------------------------

def _normalize_result(
    result: Any,
    rollback_ok: bool,
) -> dict[str, Any]:
    """
    Normalise le résultat en dict avec les champs standards.
    """
    output = _extract_output(result)

    output["success"] = False
    output["error_type"] = ERROR_TYPE_EDIT_FAILED
    output["rollback"] = rollback_ok
    output["execution_stopped"] = True

    output.setdefault(
        "error",
        DEFAULT_EDIT_ERROR_MESSAGE,
    )

    return output


def _extract_output(result: Any) -> dict[str, Any]:
    """Extrait un dict à partir de n'importe quel résultat."""
    if isinstance(result, ToolResult):
        return _from_tool_result(result)

    if isinstance(result, dict):
        return dict(result)

    return {
        "success": False,
        "error": str(result),
        "raw_result": result,
    }


def _from_tool_result(result: ToolResult) -> dict[str, Any]:
    """Convertit un ToolResult en dict."""
    try:
        return result.model_dump()
    except AttributeError:
        return {
            "success": result.success,
            "output": result.output,
            "error": result.error,
            "metadata": result.metadata,
        }


# ---------------------------------------------------------------------------
# HELPERS - CONTEXT
# ---------------------------------------------------------------------------

def _update_context(
    output: dict[str, Any],
    ctx: Any,
) -> None:
    """Met à jour ctx.last_result."""
    try:
        ctx.last_result = json.dumps(
            output,
            ensure_ascii=False,
            default=str,
        )
    except Exception:
        ctx.last_result = str(output)


# ---------------------------------------------------------------------------
# HELPERS - LOGGING
# ---------------------------------------------------------------------------

def _log_stop() -> None:
    """Log l'arrêt du plan."""
    logger.error(
        "🚨 [EXECUTOR] STOPPING PLAN after edit failure"
    )
    logger.error(
        "🚨 [EXECUTOR] Review/debugger/retry "
        "will NOT be executed"
    )
