# agents/orchestrator/handlers/analysis/handler.py

"""
Handler ANALYSIS - Orchestrateur principal.

Ce module orchestre les 5 étapes du handler :
    1. Validation du step
    2. Récupération de l'agent
    3. Préparation du contexte
    4. Exécution + restauration
    5. Validation du contrat
"""

from __future__ import annotations

from typing import Any

from forgecode.agents.core.base_agent import AgentContext

from .agent_provider import get_analysis_agent
from .constants import (
    META_LAST_INPUT_KEY,
    META_TIMELINE_KEY,
    TIMELINE_AGENT_EXECUTED,
)
from .context_builder import build_analysis_context
from .contract_validator import validate_analysis_result
from .step_validator import (
    extract_content,
    validate_analysis_step,
)


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_analysis(
    orch: Any,
    ctx: AgentContext,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> Any:
    """
    Exécute un step d'analyse.

    INPUT :
        {
            "type": "analysis",
            "content": "..."
        }

    OUTPUT :
        {
            "analysis": "..."
        }

    L'AnalysisAgent ne doit jamais générer de plan.
    """
    # 1. Valider le step
    step = validate_analysis_step(step)
    content = extract_content(step)

    # 2. Récupérer l'agent
    agent = get_analysis_agent(orch)

    # 3. Préparer le contexte
    analysis_ctx = build_analysis_context(ctx, step, content)

    # 4. Enregistrer les métadonnées
    _record_metadata(meta, content)

    # 5. Exécuter avec restauration garantie
    result = await _run_and_restore(agent, analysis_ctx)

    # 6. Valider le contrat
    return validate_analysis_result(result)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _record_metadata(
    meta: dict[str, Any],
    content: str,
) -> None:
    """Ajoute les entrées de timeline et métadonnées."""
    if not isinstance(meta, dict):
        return

    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_AGENT_EXECUTED
    )

    meta[META_LAST_INPUT_KEY] = content


async def _run_and_restore(
    agent: Any,
    analysis_ctx: Any,
) -> Any:
    """
    Exécute l'agent avec restauration garantie du contexte.
    """
    try:
        return await agent.run(analysis_ctx.ctx)
    finally:
        analysis_ctx.restore()
