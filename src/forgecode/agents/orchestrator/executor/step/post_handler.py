# agents/orchestrator/executor/step/post_handler.py

"""
Post-traitement d'un step après exécution.

Responsabilité unique : router le résultat vers le bon
handler selon le type de step.

Délègue à :
    - review/handler.py  : handle_review_step
    - test/handler.py    : handle_test_step
    - logger.py          : log_finish
"""

from __future__ import annotations

import json
from typing import Any, Awaitable, Callable, TypeVar

from forgecode.core.logger import LoggerManager

from ..logger import log_finish
from ..review.handler import handle_review_step
from ..test.handler import handle_test_step


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)

T = TypeVar("T")


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

STEP_TYPE_REVIEW: str = "review"
STEP_TYPE_TEST: str = "test"
STEP_TYPE_FINISH: str = "finish"
STEP_TYPE_LIST: str = "list"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def handle_post_step(
    step_type: str,
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[T]], Awaitable[T]],
) -> tuple[Any, dict[str, Any]] | None:
    """
    Post-traite le résultat d'un step.

    Args:
        step_type: Type du step
        result: Résultat du step
        orch: Orchestrateur
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        run_controlled: Fonction de contrôle du parallélisme

    Returns:
        None si le pipeline continue
        (result, meta) si le pipeline doit s'arrêter
    """
    if step_type == STEP_TYPE_REVIEW:
        return await _handle_review(
            result,
            orch,
            ctx,
            exec_ctx,
            run_controlled,
        )

    if step_type == STEP_TYPE_TEST:
        return await _handle_test(
            result,
            orch,
            ctx,
            exec_ctx,
            run_controlled,
        )

    if step_type == STEP_TYPE_FINISH:
        return _handle_finish(result, exec_ctx)

    if step_type == STEP_TYPE_LIST:
        _handle_list(result)
        return None

    return None


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

async def _handle_review(
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[T]], Awaitable[T]],
) -> tuple[Any, dict[str, Any]] | None:
    """Route vers le handler review."""
    logger.info(
        "🔍 [EXECUTOR] REVIEW: result type = %s",
        type(result),
    )
    logger.info(
        "🔍 [EXECUTOR] REVIEW: result repr = %s",
        repr(result)[:200],
    )

    return await handle_review_step(
        result,
        orch,
        ctx,
        exec_ctx,
        run_controlled,
    )


async def _handle_test(
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[T]], Awaitable[T]],
) -> tuple[Any, dict[str, Any]] | None:
    """Route vers le handler test."""
    return await handle_test_step(
        result,
        orch,
        ctx,
        exec_ctx,
        run_controlled,
    )


def _handle_finish(
    result: Any,
    exec_ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """Gère le step finish."""
    log_finish()

    return (
        result,
        exec_ctx.meta,
    )


def _handle_list(result: Any) -> None:
    """
    Affiche un résumé court d'un résultat 'list'.

    Le détail complet (liste des fichiers) est loggé en DEBUG
    pour ne pas polluer les logs en mode normal.
    """
    try:
        data = _parse_list_result(result)

        if not data or not data.get("success"):
            return

        files = data.get("files", [])
        count = data.get("count", len(files) if isinstance(files, list) else 0)

        # Résumé court en INFO (toujours visible)
        logger.info(
            "🔍 [EXECUTOR] List result: %d entries (path=%s)",
            count,
            data.get("path", "."),
        )

        # Détail complet en DEBUG (verbose uniquement)
        formatted = data.get("formatted")

        if formatted:
            logger.debug("📂 Files in workspace:\n%s", formatted)
            return

        if isinstance(files, list):
            formatted_files = "\n".join(f"  📄 {f}" for f in files)
            logger.debug(
                "📂 Files in workspace:\n%s",
                formatted_files,
            )

    except Exception as exc:
        logger.debug(
            "🔧 [EXECUTOR] Could not format list result: %s",
            exc,
        )

def _parse_list_result(result: Any) -> dict[str, Any] | None:
    """Parse le résultat d'un step list."""
    if isinstance(result, str):
        try:
            return json.loads(result)
        except (json.JSONDecodeError, TypeError):
            return None

    if isinstance(result, dict):
        return result

    return None
