# agents/orchestrator/handlers/analysis/agent_provider.py

"""
Récupération de l'AnalysisAgent.

Responsabilité unique : trouver l'AnalysisAgent depuis
l'orchestrateur, par ordre de priorité :
    1. Registre 'agents'
    2. Attribut direct 'analysis'
    3. Factory 'create_analysis'

Aucun fallback vers d'autres agents n'est autorisé.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    AGENT_NAME,
    FACTORY_METHOD,
)
from .errors import ERROR_AGENT_UNAVAILABLE


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_analysis_agent(orch: Any) -> Any:
    """
    Retourne exclusivement l'AnalysisAgent.

    Ordre de recherche :
        1. orch.agents["analysis"]
        2. orch.analysis
        3. orch.agent_factory.create_analysis()

    Args:
        orch: Orchestrateur

    Returns:
        L'AnalysisAgent

    Raises:
        RuntimeError: Si aucun agent n'est trouvé
    """
    if orch is None:
        raise RuntimeError(ERROR_AGENT_UNAVAILABLE)

    agents = _get_agents_registry(orch)

    # 1. Registre
    agent = _find_in_registry(agents)
    if agent is not None:
        return agent

    # 2. Attribut direct
    agent = _find_direct_attribute(orch)
    if agent is not None:
        _try_register(agents, agent)
        return agent

    # 3. Factory
    agent = _create_via_factory(orch)
    if agent is not None:
        _try_register(agents, agent)
        return agent

    raise RuntimeError(ERROR_AGENT_UNAVAILABLE)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_agents_registry(orch: Any) -> Any | None:
    """Récupère le registre 'agents'."""
    return getattr(orch, "agents", None)


def _find_in_registry(agents: Any | None) -> Any | None:
    """Cherche dans le registre 'agents'."""
    if agents is None:
        return None

    try:
        return agents.get(AGENT_NAME)
    except (AttributeError, TypeError):
        return None


def _find_direct_attribute(orch: Any) -> Any | None:
    """Cherche sur l'attribut direct 'analysis'."""
    return getattr(orch, "analysis", None)


def _create_via_factory(orch: Any) -> Any | None:
    """Crée l'agent via la factory."""
    factory = getattr(orch, "agent_factory", None)

    if factory is None:
        return None

    create_method = getattr(factory, FACTORY_METHOD, None)

    if not callable(create_method):
        return None

    return create_method()


def _try_register(
    agents: Any | None,
    agent: Any,
) -> None:
    """Tente d'enregistrer l'agent dans le registre."""
    if agents is None:
        return

    try:
        agents[AGENT_NAME] = agent
    except (TypeError, AttributeError):
        pass
