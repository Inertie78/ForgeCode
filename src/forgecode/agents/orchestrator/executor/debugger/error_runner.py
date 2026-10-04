# agents/orchestrator/executor/debugger/error_runner.py

"""
Exécution du DebuggerAgent après une erreur technique.

Responsabilité unique : incrémenter retry_count, invoquer
le debugger, normaliser son résultat.

⚠️ RÈGLE ARCHITECTURALE (voir base.AgentOrchestrator.run_controlled) :
    `parallel_semaphore` est acquis par le dispatcher AVANT
    d'appeler ce module. Le sémaphore n'étant PAS réentrant,
    `run_controlled` peut être None (sémaphore déjà tenu).
    Dans ce cas, on exécute la coroutine directement.
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import (
    META_DEBUG_RESULT_KEY,
    META_DEBUGGER_FIX_APPLIED_KEY,
    META_DEBUGGER_INVOKED_KEY,
    META_RETRY_COUNT_KEY,
)
from ..types import RunControlled
from .normalizer import normalize_debug_result


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def run_debugger_after_error(
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: RunControlled,
) -> tuple[Any, dict[str, Any]]:
    """
    Lance le DebuggerAgent après une erreur technique.

    Le rollback doit avoir été effectué avant cet appel.

    Cette fonction :
        - incrémente retry_count
        - invoque le debugger
        - normalise son résultat
        - renseigne les métadonnées

    Args:
        orch: Orchestrateur
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        run_controlled: Contrôle du parallélisme (None si le
            sémaphore est déjà tenu par l'appelant).

    Returns:
        (ctx.last_result, exec_ctx.meta)
    """
    logger.warning(
        "⚠️ [EXECUTOR] Execution error "
        "⚠️ -> DebuggerAgent"
    )

    # 1. Incrémenter retry_count
    _increment_retry_count(exec_ctx)

    # 2. Récupérer le debugger AVANT toute utilisation
    debugger = _get_debugger(orch)

    # 3. Debugger indisponible
    if debugger is None:
        return _handle_debugger_unavailable(ctx, exec_ctx)

    # 4. Marquer comme invoqué
    exec_ctx.meta[META_DEBUGGER_INVOKED_KEY] = True

    # 5. Exécuter
    debug_result = await _execute_debugger(
        debugger,
        ctx,
        run_controlled,
    )

    if isinstance(debug_result, Exception):
        return _handle_debugger_error(debug_result, ctx, exec_ctx)

    # 6. Normaliser
    normalized = normalize_debug_result(debug_result)
    normalized["debugger_available"] = True

    # 7. Finaliser
    return _finalize_debugger_result(normalized, ctx, exec_ctx)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _increment_retry_count(exec_ctx: Any) -> None:
    """Incrémente le compteur de retry."""
    exec_ctx.meta[META_RETRY_COUNT_KEY] = (
        int(exec_ctx.meta.get(META_RETRY_COUNT_KEY, 0)) + 1
    )


def _get_debugger(orch: Any) -> Any | None:
    """Récupère le debugger depuis l'orchestrateur."""
    if orch is None:
        return None

    agents = getattr(orch, "agents", None)
    if agents is None:
        return None

    try:
        return agents.get("debugger")
    except (AttributeError, TypeError):
        return None


async def _execute_debugger(
    debugger: Any,
    ctx: Any,
    run_controlled: RunControlled,
) -> Any:
    """
    Exécute le debugger et capture les exceptions.

    Si `run_controlled` est None, le sémaphore est déjà tenu
    par l'appelant (dispatcher) → exécution directe.
    """
    try:
        if run_controlled is None:
            return await debugger.run(ctx)

        return await run_controlled(None, debugger.run(ctx))

    except Exception as exc:  # noqa: BLE001
        logger.exception("💥 [EXECUTOR] DebuggerAgent failed")
        return exc


def _handle_debugger_unavailable(
    ctx: Any,
    exec_ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """Gère le cas où le debugger est indisponible."""
    logger.error("🚨 [EXECUTOR] DebuggerAgent unavailable")

    normalized = {
        "valid": False,
        "fix_required": True,
        "fix_applied": False,
        "debugger_available": False,
        "error": "DebuggerAgent unavailable",
    }

    exec_ctx.meta[META_DEBUGGER_INVOKED_KEY] = False
    exec_ctx.meta[META_DEBUGGER_FIX_APPLIED_KEY] = False
    exec_ctx.meta[META_DEBUG_RESULT_KEY] = normalized

    ctx.last_result = json.dumps(
        normalized,
        ensure_ascii=False,
        default=str,
    )

    return ctx.last_result, exec_ctx.meta


def _handle_debugger_error(
    exc: Exception,
    ctx: Any,
    exec_ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """Gère le cas où le debugger a levé une exception."""
    normalized = {
        "valid": False,
        "fix_required": True,
        "fix_applied": False,
        "debugger_available": True,
        "error": "DebuggerAgent execution failed",
        "debugger_error": str(exc),
        "exception": type(exc).__name__,
    }

    exec_ctx.meta[META_DEBUGGER_FIX_APPLIED_KEY] = False
    exec_ctx.meta[META_DEBUG_RESULT_KEY] = normalized

    ctx.last_result = json.dumps(
        normalized,
        ensure_ascii=False,
        default=str,
    )

    return ctx.last_result, exec_ctx.meta


def _finalize_debugger_result(
    normalized: dict[str, Any],
    ctx: Any,
    exec_ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """Finalise le résultat du debugger."""
    exec_ctx.meta[META_DEBUG_RESULT_KEY] = normalized

    exec_ctx.meta[META_DEBUGGER_FIX_APPLIED_KEY] = bool(
        normalized.get("fix_applied", False)
    )

    ctx.last_result = json.dumps(
        normalized,
        ensure_ascii=False,
        default=str,
    )

    logger.debug(
        "🔧 [EXECUTOR] Debugger result "
        "🔧 after execution error: %s",
        ctx.last_result,
    )

    return ctx.last_result, exec_ctx.meta


__all__ = ["run_debugger_after_error"]
