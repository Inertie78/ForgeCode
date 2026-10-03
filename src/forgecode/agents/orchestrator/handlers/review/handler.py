# agents/orchestrator/handlers/review/handler.py

"""
Handler REVIEW - Orchestrateur principal.

Le contrôle du parallélisme est assuré par StepDispatcher.
Ce handler appelle directement ReviewerAgent.
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.agents.core.base_agent import AgentContext

from .agent_provider import get_reviewer_agent
from .constants import (
    CTX_REVIEWER_VERDICT_KEY,
    META_REVIEW_KEY,
    META_TIMELINE_KEY,
    TIMELINE_REVIEWER_EXECUTED,
)
from .context_preparer import prepare_review_context
from .executor import execute_reviewer


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_review(
    orch: Any,
    ctx: AgentContext,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Handler REVIEW.

    Responsabilités :
        - récupérer le ReviewerAgent
        - préparer le contexte
        - exécuter le reviewer
        - mettre à jour les métadonnées

    IMPORTANT :
        Ne PAS utiliser orch.run_controlled() ici.
        handle_review() est déjà exécuté sous le contrôle
        du StepDispatcher.
    """
    # 1. Récupérer l'agent
    reviewer_agent = get_reviewer_agent(orch)

    # 2. Préparer le contexte
    prepare_review_context(ctx)

    # 3. Exécuter
    result = await execute_reviewer(reviewer_agent, ctx)

    # 4. Mettre à jour les métadonnées
    _update_meta(meta, result)
    _update_context(ctx, result)

    # 5. Retourner le résultat en JSON
    return json.dumps(result, ensure_ascii=False)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _update_meta(
    meta: dict[str, Any],
    result: Any,
) -> None:
    """Ajoute la timeline et le review au meta."""
    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_REVIEWER_EXECUTED
    )

    meta[META_REVIEW_KEY] = result


def _update_context(
    ctx: Any,
    result: Any,
) -> None:
    """Expose le verdict pour DebuggerAgent."""
    if ctx is None:
        return

    if not hasattr(ctx, "metadata"):
        return

    ctx.metadata[CTX_REVIEWER_VERDICT_KEY] = result
