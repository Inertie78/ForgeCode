# tests/agents/orchestrator/handlers/list/test_tool_provider.py

"""
Tests unitaires pour tool_provider.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.handlers.list.tool_provider import (
    get_list_tool,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestGetListToolSuccess:
    """Tests de succès."""
    
    def test_returns_tool(self):
        """Retourne le tool s'il existe."""
        mock_tool = MagicMock()
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = mock_tool
        
        result = get_list_tool(orch)
        
        assert result.ok
        assert result.tool is mock_tool
    
    def test_calls_get_with_correct_name(self):
        """Utilise le bon nom de tool."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = MagicMock()
        
        get_list_tool(orch)
        
        orch.tools.get.assert_called_once_with("list_files")


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestGetListToolErrors:
    """Tests d'erreur."""
    
    def test_none_orch(self):
        """Erreur si orch=None."""
        result = get_list_tool(None)
        
        assert not result.ok
        assert result.error is not None
    
    def test_none_tools(self):
        """Erreur si tools=None."""
        orch = MagicMock()
        orch.tools = None
        
        result = get_list_tool(orch)
        
        assert not result.ok
    
    def test_tool_not_found(self):
        """Erreur si le tool n'existe pas."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        result = get_list_tool(orch)
        
        assert not result.ok
        
        error = result.get_error()
        assert "not found" in error.lower()