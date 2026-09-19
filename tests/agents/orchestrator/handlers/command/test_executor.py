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
    
        # APRÈS (teste le nouveau contrat) :
        @pytest.mark.asyncio
        async def test_does_not_use_run_controlled(self):
            """
            N'utilise PAS orch.run_controlled().

            RÈGLE DE PARALLÉLISME :
                Le sémaphore est acquis par le dispatcher en amont.
                Appeler run_controlled ici provoquerait un DEADLOCK
                quand max_parallel_agents == 1.
            """
            tool = AsyncMock()
            tool.run = MagicMock(return_value="result")

            orch = MagicMock()
            orch.run_controlled = AsyncMock(return_value="result")

            await execute_command_tool(orch, tool, {"command": "ls"})

            # Le tool doit être appelé directement
            tool.run.assert_called_once_with(command="ls")
            # run_controlled NE doit PAS être appelé
            orch.run_controlled.assert_not_called()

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