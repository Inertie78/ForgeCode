# tests/agents/orchestrator/handlers/read/test_executor.py

"""
Tests unitaires pour executor.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from agents.orchestrator.handlers.read.executor import (
    execute_read_tool,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExecuteReadToolSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_calls_tool_with_path(self):
        """Appelle le tool avec le path."""
        tool = AsyncMock()
        tool.run.return_value = "file content"
        
        await execute_read_tool(tool, "hello.py", {})
        
        tool.run.assert_called_once_with(path="hello.py")
    
    @pytest.mark.asyncio
    async def test_returns_result(self):
        """Retourne le résultat du tool."""
        tool = AsyncMock()
        tool.run.return_value = "content"
        
        result = await execute_read_tool(tool, "hello.py", {})
        
        assert result == "content"
    
    @pytest.mark.asyncio
    async def test_updates_timeline(self):
        """Ajoute une entrée timeline."""
        tool = AsyncMock()
        tool.run.return_value = "content"
        meta = {}
        
        await execute_read_tool(tool, "hello.py", meta)
        
        assert "timeline" in meta
        assert "hello.py" in meta["timeline"][0]


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExecuteReadToolErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_catches_exception(self):
        """Capture les exceptions."""
        tool = AsyncMock()
        tool.run.side_effect = RuntimeError("boom")
        
        result = await execute_read_tool(tool, "hello.py", {})
        
        assert isinstance(result, RuntimeError)