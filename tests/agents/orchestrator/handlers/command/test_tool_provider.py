# tests/agents/orchestrator/handlers/command/test_tool_provider.py

"""
Tests unitaires pour tool_provider.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.handlers.command.tool_provider import (
    get_command_tool,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestGetCommandToolSuccess:
    """Tests de succès."""
    
    def test_returns_tool(self):
        """Retourne le tool s'il existe et est callable."""
        mock_tool = MagicMock()
        mock_tool.run = MagicMock()
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = mock_tool
        
        result = get_command_tool(orch, "run_command")
        
        assert result is mock_tool


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestGetCommandToolErrors:
    """Tests d'erreur."""
    
    def test_none_orch(self):
        """Retourne None si orch=None."""
        result = get_command_tool(None, "run_command")
        
        assert result is None
    
    def test_none_tools(self):
        """Retourne None si tools=None."""
        orch = MagicMock()
        orch.tools = None
        
        result = get_command_tool(orch, "run_command")
        
        assert result is None
    
    def test_tool_not_found(self):
        """Retourne None si le tool n'existe pas."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        result = get_command_tool(orch, "run_command")
        
        assert result is None
    
    def test_tool_not_callable(self):
        """Retourne None si le tool n'a pas de run callable."""
        mock_tool = MagicMock(spec=[])  # Pas de méthode run
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = mock_tool
        
        result = get_command_tool(orch, "run_command")
        
        assert result is None