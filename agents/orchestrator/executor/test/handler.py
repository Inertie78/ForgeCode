# agents/orchestrator/executor/test/handler.py

"""
Handler du Test.

Responsabilité unique : analyser le résultat d'un test
et décider si le debugger doit être invoqué.
"""

from __future__ import annotations

from typing import Any, Awaitable, Callable, TypeVar

from forgecode.core.logger import LoggerManager

from ..constants import (
    META_TEST_FAILED_KEY,
    META_TEST_RESULT_KEY,
)
from ..debugger.runner import run_debugger
from ..errors.failure_detector import did_test_fail
from ..logger import log_step_result, log_test_failed


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)

T = TypeVar("T")


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def handle_test_step(
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[T]], Awaitable[T]],
) -> tuple[Any, dict[str, Any]] | None:
    """
    Analyse le résultat d'un test.

    Si les tests passent :
        → retourne None (continuer)

    Si les tests échouent :
        → invoque le DebuggerAgent
        → retourne (result, meta)

    Args:
        result: Résultat du test
        orch: Orchestrateur
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        run_controlled: Fonction de contrôle du parallélisme

    Returns:
        None si tests passés
        (result, meta) si tests échoués (avec debugger)
    """
    logger.info("🔍 [EXECUTOR] Processing test result")

    # 1. Logger le résultat
    log_step_result("test", result)

    # 2. Stocker dans le contexte
    _store_test_result(result, ctx)

    # 3. Vérifier si les tests ont échoué
    if not did_test_fail(result):
        return _handle_test_passed(exec_ctx)

    # 4. Tests échoués → debugger
    return await _handle_test_failed(
        orch,
        ctx,
        exec_ctx,
        run_controlled,
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _store_test_result(
    result: Any,
    ctx: Any,
) -> None:
    """
    Stocke le résultat du test dans ctx.metadata.
    """
    if not hasattr(ctx, "metadata"):
        return

    if not isinstance(ctx.metadata, dict):
        return

    ctx.metadata[META_TEST_RESULT_KEY] = result

    ctx.metadata["test_raw_output"] = getattr(
        result,
        "raw_output",
        str(result),
    )

    ctx.metadata["test_success"] = not did_test_fail(result)

    logger.debug(
        "🔧 [EXECUTOR] Stored test_result in ctx.metadata"
    )


def _handle_test_passed(
    exec_ctx: Any,
) -> None:
    """
    Gère le cas où les tests passent.

    Returns:
        None (continuer l'exécution)
    """
    logger.info("🔍 [EXECUTOR] Tests passed")

    exec_ctx.meta[META_TEST_FAILED_KEY] = False

async def _handle_test_failed(
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[T]], Awaitable[T]],
) -> tuple[Any, dict[str, Any]]:
    """
    Gère le cas où les tests échouent.

    Returns:
        (result, meta) après exécution du debugger
    """
    logger.warning("⚠️ [EXECUTOR] Tests failed")

    exec_ctx.meta[META_TEST_FAILED_KEY] = True

    log_test_failed()

    return await run_debugger(
        orch,
        ctx,
        exec_ctx,
        run_controlled,
    )
