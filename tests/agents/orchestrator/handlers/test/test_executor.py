# tests/agents/orchestrator/handlers/test/test_executor.py

"""
Tests unitaires pour executor.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from agents.orchestrator.handlers.test.executor import (
    execute_test_tool,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExecuteTestToolSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_returns_tool_result(self):
        """Retourne le résultat du tool."""
        expected = {"success": True}
        tool = AsyncMock()
        tool.run.return_value = expected
        
        result = await execute_test_tool(tool, {"path": "."})
        
        assert result is expected
    
    @pytest.mark.asyncio
    async def test_calls_tool_with_kwargs(self):
        """Appelle le tool avec les kwargs."""
        tool = AsyncMock()
        tool.run.return_value = {}
        
        kwargs = {"path": ".", "timeout": 120}
        
        await execute_test_tool(tool, kwargs)
        
        tool.run.assert_called_once_with(path=".", timeout=120)


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExecuteTestToolErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_catches_exception(self):
        """Capture les exceptions."""
        tool = AsyncMock()
        tool.run.side_effect = RuntimeError("boom")
        
        result = await execute_test_tool(tool, {})
        
        assert isinstance(result, dict)
        assert result["success"] is False
        assert result["error"] == "boom"
        assert result["error_type"] == "test_tool_exception"
        assert result["exception"] == "RuntimeError"