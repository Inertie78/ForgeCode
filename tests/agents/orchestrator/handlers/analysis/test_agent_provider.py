# tests/agents/orchestrator/handlers/analysis/test_agent_provider.py

"""
Tests unitaires pour agent_provider.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.handlers.analysis.agent_provider import (
    get_analysis_agent,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestGetAnalysisAgentSuccess:
    """Tests de succès."""
    
    def test_from_registry(self):
        """Trouve l'agent dans le registre."""
        expected = MagicMock()
        
        orch = MagicMock()
        orch.agents = {"analysis": expected}
        
        result = get_analysis_agent(orch)
        
        assert result is expected
    
    def test_from_direct_attribute(self):
        """Trouve l'agent sur l'attribut direct."""
        expected = MagicMock()
        
        orch = MagicMock()
        orch.agents = None
        orch.analysis = expected
        
        result = get_analysis_agent(orch)
        
        assert result is expected
    
    def test_from_factory(self):
        """Crée l'agent via la factory."""
        expected = MagicMock()
        
        orch = MagicMock()
        orch.agents = None
        orch.analysis = None
        orch.agent_factory.create_analysis.return_value = expected
        
        result = get_analysis_agent(orch)
        
        assert result is expected
    
    def test_registry_priority(self):
        """Le registre a priorité sur l'attribut direct."""
        from_registry = MagicMock()
        from_attribute = MagicMock()
        
        orch = MagicMock()
        orch.agents = {"analysis": from_registry}
        orch.analysis = from_attribute
        
        result = get_analysis_agent(orch)
        
        assert result is from_registry


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestGetAnalysisAgentErrors:
    """Tests d'erreur."""
    
    def test_none_orch(self):
        """Rejette None."""
        with pytest.raises(RuntimeError):
            get_analysis_agent(None)
    
    def test_no_agent_available(self):
        """Rejette si aucun agent n'est trouvé."""
        orch = MagicMock()
        orch.agents = None
        orch.analysis = None
        orch.agent_factory.create_analysis.return_value = None
        
        with pytest.raises(RuntimeError, match="AnalysisAgent is unavailable"):
            get_analysis_agent(orch)