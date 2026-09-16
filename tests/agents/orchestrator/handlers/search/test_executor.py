# tests/agents/orchestrator/handlers/search/test_executor.py

"""
Tests unitaires pour executor.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.orchestrator.handlers.search.executor import (
    execute_search,
)


# ---------------------------------------------------------------------------
# AUTO-MOCK PATCHPIPELINE.RUN
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _mock_patch_pipeline():
    """
    Auto-mock PatchPipeline.run pour éviter les warnings
    de coroutine non attendue.
    
    Ce test ne teste PAS PatchPipeline directement.
    """
    with patch(
        "agents.orchestrator.patch_pipeline.PatchPipeline.run",
        new_callable=AsyncMock,
    ):
        yield


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExecuteSearchSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_calls_tool_with_correct_args(self):
        """Appelle le tool avec les bons arguments."""
        tool = AsyncMock()
        tool.run.return_value = {"matches": []}
        
        args = {
            "path": ".",
            "query": "hello",
            "regex": False,
            "max_results": 50,
        }
        meta = {}
        
        await execute_search(tool, args, meta)
        
        tool.run.assert_called_once_with(
            path=".",
            query="hello",
            regex=False,
            max_results=50,
        )
    
    @pytest.mark.asyncio
    async def test_returns_tool_result(self):
        """Retourne le résultat du tool."""
        expected = {"matches": ["a"]}
        tool = AsyncMock()
        tool.run.return_value = expected
        
        args = {
            "path": ".",
            "query": "hello",
            "regex": False,
            "max_results": 50,
        }
        
        result = await execute_search(tool, args, {})
        
        assert result is expected
    
    @pytest.mark.asyncio
    async def test_adds_timeline_entry(self):
        """Ajoute une entrée dans la timeline."""
        tool = AsyncMock()
        tool.run.return_value = {}
        
        args = {
            "path": ".",
            "query": "hello",
            "regex": False,
            "max_results": 50,
        }
        meta = {}
        
        await execute_search(tool, args, meta)
        
        assert "timeline" in meta
        assert len(meta["timeline"]) == 1
        assert "hello" in meta["timeline"][0]


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExecuteSearchErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_returns_exception_on_error(self):
        """Retourne l'exception au lieu de la lever."""
        tool = AsyncMock()
        tool.run.side_effect = RuntimeError("boom")
        
        args = {
            "path": ".",
            "query": "hello",
            "regex": False,
            "max_results": 50,
        }
        
        result = await execute_search(tool, args, {})
        
        assert isinstance(result, RuntimeError)
        assert str(result) == "boom"