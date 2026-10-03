# agents/orchestrator/handlers/review/executor.py

"""
Exécution du ReviewerAgent.

Responsabilité unique : appeler l'agent et gérer les exceptions.

IMPORTANT :
    Le contrôle du parallélisme est assuré par StepDispatcher.
    Ce module appelle directement l'agent (pas de run_controlled()).
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_reviewer(
    agent: Any,
    ctx: Any,
) -> Any:
    """
    Exécute le ReviewerAgent.

    Args:
        agent: ReviewerAgent
        ctx: Contexte

    Returns:
        Résultat de l'agent OU dict d'erreur

    Raises:
        Aucune : capture toutes les exceptions
    """
    try:
        return await agent.run(ctx)

    except Exception as exc:
        logger.exception("💥 [REVIEW HANDLER] Error: %s", exc)
        raise
