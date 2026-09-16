# tests/agents/orchestrator/handlers/command/test_executor.py

"""
Tests unitaires pour executor.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.command.executor import (
    execute_command_tool,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExecuteCommandToolSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_returns_tool_result(self):
        """Retourne le résultat du tool."""
        expected = {"success": True}
        
        tool = AsyncMock()
        tool.run = MagicMock(return_value=expected)
        
        orch = MagicMock()
        orch.run_controlled = AsyncMock(return_value=expected)
        
        result = await execute_command_tool(orch, tool, {})
        
        assert result is expected
    
    @pytest.mark.asyncio
    async def test_uses_run_controlled(self):
        """Utilise orch.run_controlled()."""
        tool = AsyncMock()
        tool.run = MagicMock(return_value="result")
        
        orch = MagicMock()
        orch.run_controlled = AsyncMock(return_value="result")
        
        await execute_command_tool(orch, tool, {"command": "ls"})
        
        orch.run_controlled.assert_called_once()


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExecuteCommandToolErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_catches_exception(self):
        """Capture les exceptions."""
        tool = MagicMock()
        tool.run = MagicMock(side_effect=RuntimeError("boom"))
        
        orch = MagicMock()
        orch.run_controlled = AsyncMock(side_effect=RuntimeError("boom"))
        
        result = await execute_command_tool(orch, tool, {})
        
        assert isinstance(result, dict)
        assert result["success"] is False
        assert result["error"] == "boom"
        assert result["error_type"] == "command_execution_error"