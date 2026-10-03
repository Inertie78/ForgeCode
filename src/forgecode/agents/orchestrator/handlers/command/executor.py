# agents/orchestrator/handlers/command/executor.py

"""
Exécution d'un tool depuis un handler COMMAND.

RESPONSABILITÉ UNIQUE
---------------------
Invoquer `tool.run(**args)` (async ou sync) et convertir les
exceptions en résultats d'erreur normalisés.

RÈGLE DE PARALLÉLISME (CRITIQUE)
--------------------------------
Le sémaphore `orch.parallel_semaphore` est acquis par le
dispatcher, à un SEUL endroit de la pile d'appel :

    step_dispatcher.generic.dispatch_handler
        → step_dispatcher.runner.run_controlled
            → orch.run_controlled
                → async with orch.parallel_semaphore: ...

Aucun descendant du handler (ce module inclus) NE DOIT rappeler
`orch.run_controlled()`. Sinon : DEADLOCK quand
`max_parallel_agents == 1`, car `asyncio.Semaphore` n'est PAS
réentrant.

Voir la docstring de `StepDispatcher` pour la règle complète.
"""

from __future__ import annotations

import asyncio
import inspect
import time

from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_command_tool(
    orch: Any,
    tool: Any,
    args: dict[str, Any],
) -> Any:
    """
    Exécute un tool SANS ré-acquérir le sémaphore.

    Le contrôle du parallélisme a déjà été effectué en amont par
    `dispatch_handler → run_controlled → orch.run_controlled`.

    Le paramètre `orch` est conservé pour compatibilité de signature
    mais n'est PAS utilisé pour l'acquisition du sémaphore.

    Args:
        orch: Orchestrateur (non utilisé pour le parallélisme ici).
        tool: Instance du tool à exécuter (doit exposer `run`).
        args: Arguments à passer à `tool.run(**args)`.

    Returns:
        Le résultat brut du tool (ToolResult, dict, etc.) en cas de
        succès, OU un dict d'erreur normalisé en cas d'exception.
    """
    t0 = time.monotonic()
    tool_class = type(tool).__name__

    logger.debug(
        "[EXEC] START tool=%s args_keys=%s",
        tool_class,
        list(args.keys()),
    )

    # ------------------------------------------------------------------
    # 1. Vérifier que le tool expose une méthode run
    # ------------------------------------------------------------------
    run_method = getattr(tool, "run", None)

    if run_method is None:
        logger.error("[EXEC] %s has no run method", tool_class)
        return _build_error_result(
            AttributeError(
                f"Tool {tool_class} has no run method"
            )
        )

    # ------------------------------------------------------------------
    # 2. Détecter si run est async ou sync
    # ------------------------------------------------------------------
    try:
        is_async = inspect.iscoroutinefunction(run_method)
    except Exception as exc:  # pragma: no cover — défensif
        logger.error(
            "[EXEC] iscoroutinefunction failed: %s: %s",
            type(exc).__name__,
            exc,
        )
        is_async = False

    logger.debug(
        "[EXEC] is_async=%s elapsed=%.3fs",
        is_async,
        time.monotonic() - t0,
    )

    # ------------------------------------------------------------------
    # 3. Exécuter le tool — SANS ré-acquérir le sémaphore
    # ------------------------------------------------------------------
    try:
        if is_async:
            result = await run_method(**args)
        else:
            # Un tool sync bloquerait l'event loop : on l'exécute
            # dans un thread dédié.
            result = await asyncio.to_thread(
                run_method, **args
            )

        logger.debug(
            "[EXEC] DONE tool=%s elapsed=%.3fs",
            tool_class,
            time.monotonic() - t0,
        )
        return result

    except asyncio.CancelledError:
        # Annulation coopérative : propager sans la masquer.
        logger.warning(
            "[EXEC] CANCELLED tool=%s elapsed=%.3fs",
            tool_class,
            time.monotonic() - t0,
        )
        raise

    except Exception as exc:
        logger.error(
            "[EXEC] EXCEPTION tool=%s elapsed=%.3fs %s: %s",
            tool_class,
            time.monotonic() - t0,
            type(exc).__name__,
            exc,
        )
        return _build_error_result(exc)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _build_error_result(
    exc: Exception,
) -> dict[str, Any]:
    """
    Construit un dict d'erreur normalisé depuis une exception.

    Le format est volontairement aligné sur celui utilisé par les
    autres handlers (voir `handle_command._build_error_result`).
    """
    return {
        "success": False,
        "error": str(exc),
        "error_type": "command_execution_error",
        "exception": type(exc).__name__,
    }
