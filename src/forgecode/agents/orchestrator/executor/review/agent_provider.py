# agents/orchestrator/executor/review/agent_provider.py

"""
Récupération du ReviewerAgent.

Responsabilité unique : fournir le ReviewerAgent ou lever
une exception claire si indisponible.
"""

from __future__ import annotations

from typing import Any

from .constants import AGENT_NAME, FACTORY_METHOD
from .errors import ERROR_ORCH_UNAVAILABLE, ERROR_REVIEWER_UNAVAILABLE


def get_reviewer_agent(orch: Any) -> Any:
    """
    Récupère le ReviewerAgent depuis l'orchestrateur.

    Ordre de résolution :
        1. orch.agents["reviewer"]
        2. orch.agent_factory.create_reviewer()

    Effet de bord : enregistre l'agent dans orch.agents.
    """
    _check_orchestrator(orch)

    agent = _find_in_registry(orch)

    if agent is None:
        agent = _create_via_factory(orch)

    _register_agent(orch, agent)

    return agent


def _check_orchestrator(orch: Any) -> None:
    if orch is None:
        raise RuntimeError(ERROR_ORCH_UNAVAILABLE)


def _find_in_registry(orch: Any) -> Any | None:
    agents = getattr(orch, "agents", None)
    if agents is None:
        return None
    try:
        return agents.get(AGENT_NAME)
    except (AttributeError, TypeError):
        return None


def _create_via_factory(orch: Any) -> Any:
    factory = getattr(orch, "agent_factory", None)
    if factory is None:
        raise RuntimeError(ERROR_REVIEWER_UNAVAILABLE)
    create_method = getattr(factory, FACTORY_METHOD, None)
    if not callable(create_method):
        raise RuntimeError(ERROR_REVIEWER_UNAVAILABLE)
    agent = create_method()
    if agent is None:
        raise RuntimeError(ERROR_REVIEWER_UNAVAILABLE)
    return agent


def _register_agent(orch: Any, agent: Any) -> None:
    agents = getattr(orch, "agents", None)
    if agents is None:
        return
    try:
        agents[AGENT_NAME] = agent
    except (TypeError, AttributeError):
        pass


__all__ = ["get_reviewer_agent"]
