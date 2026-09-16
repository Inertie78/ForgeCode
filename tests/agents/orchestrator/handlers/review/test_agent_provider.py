# tests/agents/orchestrator/handlers/review/test_agent_provider.py

"""
Tests unitaires pour agent_provider.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.handlers.review.agent_provider import (
    get_reviewer_agent,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestGetReviewerAgentSuccess:
    """Tests de succès."""
    
    def test_from_registry(self):
        """Trouve dans orch.agents."""
        expected = MagicMock()
        
        orch = MagicMock()
        orch.agents = {"reviewer": expected}
        
        result = get_reviewer_agent(orch)
        
        assert result is expected
    
    def test_from_factory(self):
        """Crée via factory si absent du registry."""
        expected = MagicMock()
        
        orch = MagicMock()
        orch.agents = {}
        orch.agent_factory.create_reviewer.return_value = expected
        
        result = get_reviewer_agent(orch)
        
        assert result is expected
    
    def test_registers_new_agent(self):
        """Enregistre l'agent créé."""
        expected = MagicMock()
        
        orch = MagicMock()
        orch.agents = {}
        orch.agent_factory.create_reviewer.return_value = expected
        
        get_reviewer_agent(orch)
        
        assert orch.agents["reviewer"] is expected


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestGetReviewerAgentErrors:
    """Tests d'erreur."""
    
    def test_none_orch(self):
        """Rejette None."""
        with pytest.raises(RuntimeError, match="unavailable"):
            get_reviewer_agent(None)
    
    def test_no_factory(self):
        """Rejette si pas de factory."""
        orch = MagicMock()
        orch.agents = None
        orch.agent_factory = None
        
        with pytest.raises(RuntimeError, match="unavailable"):
            get_reviewer_agent(orch)
    
    def test_factory_returns_none(self):
        """Rejette si factory retourne None."""
        orch = MagicMock()
        orch.agents = None
        orch.agent_factory.create_reviewer.return_value = None
        
        with pytest.raises(RuntimeError, match="unavailable"):
            get_reviewer_agent(orch)