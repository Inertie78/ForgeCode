# tests/agents/orchestrator/handlers/search/test_tool_provider.py

"""
Tests unitaires pour tool_provider.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

from agents.orchestrator.handlers.search.tool_provider import (
    get_search_tool,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestGetSearchToolSuccess:
    """Tests de succès."""
    
    def test_returns_tool_when_available(self):
        """Retourne le tool s'il existe."""
        mock_tool = MagicMock()
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = mock_tool
        
        result = get_search_tool(orch)
        
        assert result is mock_tool
    
    def test_calls_get_with_correct_name(self):
        """Appelle get() avec le bon nom de tool."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = MagicMock()
        
        get_search_tool(orch)
        
        orch.tools.get.assert_called_once_with("search_in_files")


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestGetSearchToolErrors:
    """Tests d'erreur."""
    
    def test_missing_orch_tools(self):
        """Erreur si orch.tools est absent."""
        orch = MagicMock(spec=[])  # Pas d'attribut 'tools'
        
        result = get_search_tool(orch)
        
        assert isinstance(result, str)
        data = json.loads(result)
        assert "error" in data
    
    def test_none_tools(self):
        """Erreur si orch.tools est None."""
        orch = MagicMock()
        orch.tools = None
        
        result = get_search_tool(orch)
        
        assert isinstance(result, str)
    
    def test_tool_not_found(self):
        """Erreur si le tool n'existe pas."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        result = get_search_tool(orch)
        
        assert isinstance(result, str)
        data = json.loads(result)
        assert "not found" in data["error"].lower()