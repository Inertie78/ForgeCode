# tests/agents/orchestrator/handlers/ast_edit/test_tool_provider.py

"""
Tests unitaires pour tool_provider.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.handlers.ast_edit.tool_provider import (
    get_ast_tool,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestGetAstToolSuccess:
    """Tests de succès."""
    
    def test_returns_tool(self):
        """Retourne le tool s'il existe."""
        mock_tool = MagicMock()
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = mock_tool
        
        result = get_ast_tool(orch)
        
        assert result.ok
        assert result.tool is mock_tool


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestGetAstToolErrors:
    """Tests d'erreur."""
    
    def test_none_orch(self):
        """Erreur si orch=None."""
        result = get_ast_tool(None)
        
        assert not result.ok
    
    def test_none_tools(self):
        """Erreur si tools=None."""
        orch = MagicMock()
        orch.tools = None
        
        result = get_ast_tool(orch)
        
        assert not result.ok
    
    def test_tool_not_found(self):
        """Erreur si tool absent."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        result = get_ast_tool(orch)
        
        assert not result.ok
        error = result.get_error()
        assert "not found" in error.lower()