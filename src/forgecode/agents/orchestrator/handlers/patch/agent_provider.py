# agents/orchestrator/handlers/patch/agent_provider.py

"""
Récupération du ReviewerStrictAgent.

Responsabilité unique : fournir le ReviewerStrictAgent.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    AGENT_NAME,
    FACTORY_METHOD,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_reviewer_strict_agent(orch: Any) -> Any:
    """
    Récupère ou crée le ReviewerStrictAgent.

    Effet de bord : enregistre l'agent dans orch.agents.

    Args:
        orch: Orchestrateur

    Returns:
        Le ReviewerStrictAgent
    """
    agent = _find_in_registry(orch)

    if agent is None:
        agent = _create_via_factory(orch)

    _register_agent(orch, agent)

    return agent


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _find_in_registry(orch: Any) -> Any | None:
    """Cherche dans orch.agents."""
    agents = getattr(orch, "agents", None)

    if agents is None:
        return None

    try:
        return agents.get(AGENT_NAME)
    except (AttributeError, TypeError):
        return None


def _create_via_factory(orch: Any) -> Any:
    """Crée via la factory."""
    factory = getattr(orch, "agent_factory", None)

    if factory is None:
        return None

    create_method = getattr(factory, FACTORY_METHOD, None)

    if not callable(create_method):
        return None

    return create_method()


def _register_agent(orch: Any, agent: Any) -> None:
    """Enregistre l'agent."""
    agents = getattr(orch, "agents", None)

    if agents is None or agent is None:
        return

    try:
        agents[AGENT_NAME] = agent
    except (TypeError, AttributeError):
        pass
