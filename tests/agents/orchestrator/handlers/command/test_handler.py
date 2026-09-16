# tests/agents/orchestrator/handlers/command/test_handler.py

"""
Tests d'intégration pour handle_command.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.command import handle_command


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    """Orchestrateur avec un tool mocké."""
    tool = MagicMock()
    tool.run = MagicMock(return_value={"success": True})
    
    orch = MagicMock()
    orch.tools = MagicMock()
    orch.tools.get.return_value = tool
    orch.run_controlled = AsyncMock(return_value={"success": True})
    orch.logger = MagicMock()
    
    return orch


@pytest.fixture
def ctx():
    """Contexte mocké."""
    return MagicMock()


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandleCommandSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_run_command(self, mock_orch, ctx):
        """Exécute une commande simple."""
        step = {
            "tool": "run_command",
            "command": "ls",
        }
        meta = {"timeline": []}
        
        result = await handle_command(mock_orch, ctx, step, meta)
        
        assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_run_tests(self, mock_orch, ctx):
        """Exécute des tests."""
        step = {
            "tool": "run_tests",
            "path": ".",
        }
        meta = {"timeline": []}
        
        result = await handle_command(mock_orch, ctx, step, meta)
        
        assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_with_args_key(self, mock_orch, ctx):
        """Utilise step['args']."""
        step = {
            "tool": "run_command",
            "args": {"command": "ls"},
        }
        meta = {"timeline": []}
        
        result = await handle_command(mock_orch, ctx, step, meta)
        
        assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_updates_timeline(self, mock_orch, ctx):
        """Ajoute à la timeline."""
        step = {"tool": "run_command", "command": "ls"}
        meta = {"timeline": []}
        
        await handle_command(mock_orch, ctx, step, meta)
        
        assert len(meta["timeline"]) > 0


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandleCommandErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_missing_tool(self, mock_orch, ctx):
        """Erreur si tool manquant."""
        step = {"command": "ls"}
        meta = {"timeline": []}
        
        result = await handle_command(mock_orch, ctx, step, meta)
        
        assert result["success"] is False
        assert "Missing 'tool'" in result["error"]
    
    @pytest.mark.asyncio
    async def test_missing_required_command(self, mock_orch, ctx):
        """Erreur si command manquant pour run_command."""
        step = {"tool": "run_command"}
        meta = {"timeline": []}
        
        result = await handle_command(mock_orch, ctx, step, meta)
        
        assert result["success"] is False
        assert "Missing required" in result["error"]
    
    @pytest.mark.asyncio
    async def test_tool_not_found(self, ctx):
        """Erreur si tool introuvable."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        orch.logger = MagicMock()
        
        step = {"tool": "unknown_tool"}
        meta = {"timeline": []}
        
        result = await handle_command(orch, ctx, step, meta)
        
        assert result["success"] is False
        assert "not found" in result["error"].lower()