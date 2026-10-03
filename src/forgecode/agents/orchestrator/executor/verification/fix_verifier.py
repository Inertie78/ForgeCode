# agents/orchestrator/executor/verification/fix_verifier.py

"""
Vérification d'un fix en ré-exécutant les tests.

Responsabilité unique : trouver le step de test dans le plan
et le ré-exécuter pour confirmer que le fix est effectif.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from ..errors.failure_detector import did_test_fail
from ..step.executor import execute_step


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

STEP_TYPE_TEST: str = "test"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def verify_fix_by_test(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    exec_ctx: Any,
    steps: list[dict[str, Any]],
) -> bool:
    """
    Vérifie le fix en ré-exécutant les tests.

    Args:
        orch: Orchestrateur
        dispatcher: StepDispatcher
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        steps: Liste des steps du plan

    Returns:
        True si les tests passent après le fix
        False sinon
    """
    test_step = _find_test_step(steps)

    if test_step is None:
        logger.warning(
            "⚠️ [EXECUTOR] No test step found for verification"
        )
        return False

    try:
        test_result = await execute_step(
            orch,
            dispatcher,
            ctx,
            test_step,
            exec_ctx,
        )

    except Exception as exc:
        logger.error(
            "🚨 [EXECUTOR] Verification test failed: %s",
            exc,
        )
        return False

    if did_test_fail(test_result):
        logger.warning(
            "⚠️ [EXECUTOR] Verification: tests still failing"
        )
        return False

    logger.info(
        "🔍 [EXECUTOR] Verification: tests passed!"
    )
    return True


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _find_test_step(
    steps: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Trouve le premier step de type 'test'."""
    if not isinstance(steps, list):
        return None

    for step in steps:
        if not isinstance(step, dict):
            continue

        if step.get("type") == STEP_TYPE_TEST:
            return step

    return None
