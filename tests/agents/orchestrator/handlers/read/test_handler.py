# tests/agents/orchestrator/handlers/read/test_handler.py

"""
Tests d'intégration pour handle_read.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.read import handle_read


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@dataclass
class MockToolResult:
    """Mock de ToolResult."""
    success: bool
    output: str | None = None
    error: str | None = None


@pytest.fixture
def mock_orch():
    """Orchestrateur avec read_file mocké."""
    tool = AsyncMock()
    tool.run.return_value = MockToolResult(
        success=True,
        output="file content",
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

class TestHandleReadSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_returns_json(self, mock_orch, ctx):
        """Retourne une chaîne JSON."""
        step = {"path": "hello.py"}
        meta = {}
        
        result = await handle_read(mock_orch, ctx, step, meta)
        
        assert isinstance(result, str)
        data = json.loads(result)
        assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_updates_timeline(self, mock_orch, ctx):
        """Met à jour la timeline."""
        step = {"path": "hello.py"}
        meta = {}
        
        await handle_read(mock_orch, ctx, step, meta)
        
        assert "timeline" in meta


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandleReadErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_missing_path(self, mock_orch, ctx):
        """Erreur si path manquant."""
        step = {}
        meta = {}
        
        result = await handle_read(mock_orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_missing_tools(self, ctx):
        """Erreur si tools manquants."""
        orch = MagicMock()
        orch.tools = None
        
        step = {"path": "hello.py"}
        meta = {}
        
        result = await handle_read(orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_tool_not_found(self, ctx):
        """Erreur si tool introuvable."""
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = None
        
        step = {"path": "hello.py"}
        meta = {}
        
        result = await handle_read(orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data