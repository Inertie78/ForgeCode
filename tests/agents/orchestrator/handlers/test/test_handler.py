# tests/agents/orchestrator/handlers/test/test_handler.py

"""
Tests d'intégration pour handle_test.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.test import handle_test


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    """Orchestrateur avec un tool de test mocké."""
    tool = AsyncMock()
    tool.run.return_value = {"success": True, "output": "tests passed"}
    
    orch = MagicMock()
    orch.tools = MagicMock()
    orch.tools.get.return_value = tool
    
    return orch


@pytest.fixture
def ctx():
    """Contexte mocké."""
    ctx = MagicMock()
    ctx.metadata = {}
    return ctx


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandleTestSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_returns_tool_result(self, mock_orch, ctx):
        """Retourne le résultat du tool."""
        step = {"path": "."}
        meta = {}
        
        result = await handle_test(mock_orch, ctx, step, meta)
        
        assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_updates_meta(self, mock_orch, ctx):
        """Met à jour meta."""
        step = {"path": "."}
        meta = {}
        
        await handle_test(mock_orch, ctx, step, meta)
        
        assert "timeline" in meta
        assert "test_result" in meta
    
    @pytest.mark.asyncio
    async def test_uses_custom_tool(self, ctx):
        """Utilise un tool personnalisé."""
        custom_tool = AsyncMock()
        custom_tool.run.return_value = {"success": True}
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = custom_tool
        
        step = {"tool": "my_test_tool", "path": "."}
        meta = {}
        
        await handle_test(orch, ctx, step, meta)
        
        orch.tools.get.assert_called_with("my_test_tool")


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandleTestErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_none_orch(self, ctx):
        """Erreur si orch=None."""
        step = {"path": "."}
        meta = {}
        
        result = await handle_test(None, ctx, step, meta)
        
        assert result["success"] is False
        assert result["error_type"] == "orchestrator_unavailable"
        assert "[Test] Orchestrator unavailable" in meta["timeline"]
    
    @pytest.mark.asyncio
    async def test_none_tools(self, ctx):
        """Erreur si tools=None."""
        orch = MagicMock()
        orch.tools = None
        
        step = {"path": "."}
        meta = {}
        
        result = await handle_test(orch, ctx, step, meta)
        
        assert result["success"] is False
        assert result["error_type"] == "tools_unavailable"
    
    @pytest.mark.asyncio
    async def test_tool_not_found(self, ctx):
        """Erreur si tool introuvable."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        step = {"tool": "missing_tool"}
        meta = {}
        
        result = await handle_test(orch, ctx, step, meta)
        
        assert result["success"] is False
        assert result["error_type"] == "tool_unavailable"
        assert "missing_tool" in result["error"]