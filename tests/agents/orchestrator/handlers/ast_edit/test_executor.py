# tests/agents/orchestrator/handlers/ast_edit/test_executor.py

"""
Tests unitaires pour executor.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from agents.orchestrator.handlers.ast_edit.args_extractor import (
    extract_ast_edit_args,
)
from agents.orchestrator.handlers.ast_edit.executor import (
    execute_ast_tool,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def valid_args():
    """Arguments valides."""
    return extract_ast_edit_args({
        "path": "hello.py",
        "operation": "rename_symbol",
        "target": {"symbol": "greet", "new_name": "say_hello"},
    })


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExecuteAstToolSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_calls_tool_with_args(self, valid_args):
        """Appelle le tool avec les args."""
        tool = AsyncMock()
        tool.run.return_value = {"success": True}
        
        await execute_ast_tool(tool, valid_args, {})
        
        tool.run.assert_called_once()
        call_kwargs = tool.run.call_args.kwargs
        assert call_kwargs["path"] == "hello.py"
        assert call_kwargs["operation"] == "rename_symbol"
    
    @pytest.mark.asyncio
    async def test_updates_timeline(self, valid_args):
        """Met à jour la timeline."""
        tool = AsyncMock()
        tool.run.return_value = {}
        meta = {}
        
        await execute_ast_tool(tool, valid_args, meta)
        
        assert "timeline" in meta


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExecuteAstToolErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_catches_exception(self, valid_args):
        """Capture les exceptions."""
        tool = AsyncMock()
        tool.run.side_effect = RuntimeError("boom")
        
        result = await execute_ast_tool(tool, valid_args, {})
        
        assert isinstance(result, RuntimeError)