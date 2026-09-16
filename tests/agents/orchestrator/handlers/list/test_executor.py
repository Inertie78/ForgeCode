# tests/agents/orchestrator/handlers/list/test_executor.py

"""
Tests unitaires pour executor.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from agents.orchestrator.handlers.list.args_extractor import (
    extract_list_args,
)
from agents.orchestrator.handlers.list.executor import (
    execute_list_tool,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def valid_args():
    """Arguments valides pour les tests."""
    return extract_list_args({
        "path": ".",
        "max_depth": 4,
        "include_dirs": False,
    })


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExecuteListToolSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_calls_tool_with_args(self, valid_args):
        """Appelle le tool avec les args."""
        tool = AsyncMock()
        tool.run.return_value = ["a.py", "b.py"]
        
        await execute_list_tool(tool, valid_args, {})
        
        tool.run.assert_called_once_with(
            path=".",
            max_depth=4,
            include_dirs=False,
        )
    
    @pytest.mark.asyncio
    async def test_returns_result(self, valid_args):
        """Retourne le résultat."""
        expected = ["a.py"]
        tool = AsyncMock()
        tool.run.return_value = expected
        
        result = await execute_list_tool(tool, valid_args, {})
        
        assert result is expected
    
    @pytest.mark.asyncio
    async def test_updates_timeline(self, valid_args):
        """Met à jour la timeline."""
        tool = AsyncMock()
        tool.run.return_value = []
        meta = {}
        
        await execute_list_tool(tool, valid_args, meta)
        
        assert "timeline" in meta


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExecuteListToolErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_catches_exception(self, valid_args):
        """Capture les exceptions."""
        tool = AsyncMock()
        tool.run.side_effect = RuntimeError("boom")
        
        result = await execute_list_tool(tool, valid_args, {})
        
        assert isinstance(result, RuntimeError)