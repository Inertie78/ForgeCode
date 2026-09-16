# tests/agents/orchestrator/handlers/search/test_handler.py

"""
Tests d'intégration pour handle_search.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.search import handle_search


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@dataclass
class MockToolResult:
    """Mock de ToolResult."""
    success: bool
    output: Any = None
    error: str | None = None


@pytest.fixture
def mock_orch():
    """Orchestrateur mocké avec un tool de recherche."""
    tool = AsyncMock()
    tool.run.return_value = MockToolResult(
        success=True,
        output=[
            {"file": "a.py", "line": 1, "content": "hello"},
        ],
    )
    
    orch = MagicMock()
    orch.tools = MagicMock()
    orch.tools.get.return_value = tool
    
    return orch


@pytest.fixture
def ctx():
    """Contexte mocké."""
    return MagicMock()


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandleSearchSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_returns_json_string(self, mock_orch, ctx):
        """Retourne une chaîne JSON."""
        step = {"query": "hello"}
        meta = {}
        
        result = await handle_search(mock_orch, ctx, step, meta)
        
        assert isinstance(result, str)
        data = json.loads(result)
        assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_updates_meta(self, mock_orch, ctx):
        """Met à jour les métadonnées."""
        step = {"query": "hello"}
        meta = {}
        
        await handle_search(mock_orch, ctx, step, meta)
        
        assert "timeline" in meta


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandleSearchErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_missing_query(self, mock_orch, ctx):
        """Erreur si query manquante."""
        step = {}
        meta = {}
        
        result = await handle_search(mock_orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_missing_tools(self, ctx):
        """Erreur si tools manquants."""
        orch = MagicMock()
        orch.tools = None
        
        step = {"query": "hello"}
        meta = {}
        
        result = await handle_search(orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_tool_not_found(self, ctx):
        """Erreur si le tool n'existe pas."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        step = {"query": "hello"}
        meta = {}
        
        result = await handle_search(orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data