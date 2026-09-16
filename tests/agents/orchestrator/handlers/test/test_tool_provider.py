# tests/agents/orchestrator/handlers/test/test_tool_provider.py

"""
Tests unitaires pour tool_provider.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.handlers.test.tool_provider import (
    ToolError,
    ToolProviderResult,
    get_test_tool,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_error(result: ToolProviderResult) -> ToolError:
    """
    Récupère l'erreur d'un résultat échoué.
    
    Utilise get_error() qui garantit une ToolError.
    """
    assert result.failed
    return result.get_error()


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestGetTestToolSuccess:
    """Tests de succès."""
    
    def test_default_tool(self):
        """Utilise 'run_tests' par défaut."""
        mock_tool = MagicMock()
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = mock_tool
        
        result = get_test_tool(orch, {})
        
        assert result.ok
        assert result.tool is mock_tool
        assert result.tool_name == "run_tests"
    
    def test_custom_tool_from_step(self):
        """Utilise step['tool'] si présent."""
        mock_tool = MagicMock()
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = mock_tool
        
        step = {"tool": "custom_test_tool"}
        result = get_test_tool(orch, step)
        
        assert result.ok
        assert result.tool_name == "custom_test_tool"
        orch.tools.get.assert_called_once_with("custom_test_tool")


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestGetTestToolErrors:
    """Tests d'erreur."""
    
    def test_none_orch(self):
        """Erreur si orch est None."""
        result = get_test_tool(None, {})
        
        error = _get_error(result)
        assert error["error_type"] == "orchestrator_unavailable"
    
    def test_none_tools(self):
        """Erreur si tools est None."""
        orch = MagicMock()
        orch.tools = None
        
        result = get_test_tool(orch, {})
        
        error = _get_error(result)
        assert error["error_type"] == "tools_unavailable"
    
    def test_tool_not_found(self):
        """Erreur si le tool n'existe pas."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        result = get_test_tool(orch, {})
        
        error = _get_error(result)
        assert error["error_type"] == "tool_unavailable"
        assert "run_tests" in error["error"]
    
    def test_attribute_error_on_get(self):
        """Erreur si tools.get lève AttributeError."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.side_effect = AttributeError("boom")
        
        result = get_test_tool(orch, {})
        
        error = _get_error(result)
        assert error["error_type"] == "tool_unavailable"