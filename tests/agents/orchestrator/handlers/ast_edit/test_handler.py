# tests/agents/orchestrator/handlers/ast_edit/test_handler.py

"""
Tests d'intégration pour handle_ast_edit.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.ast_edit import handle_ast_edit


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@dataclass
class MockToolResult:
    """Mock de ToolResult."""
    success: bool
    output: dict | None = None
    error: str | None = None


@pytest.fixture
def mock_orch():
    """Orchestrateur avec ast_edit mocké."""
    tool = AsyncMock()
    tool.run.return_value = MockToolResult(
        success=True,
        output={"modified": True},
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

class TestHandleAstEditSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_rename_symbol(self, mock_orch, ctx):
        """Test rename_symbol."""
        step = {
            "path": "hello.py",
            "operation": "rename_symbol",
            "target": {"symbol": "greet", "new_name": "say_hello"},
        }
        meta = {}
        
        result = await handle_ast_edit(mock_orch, ctx, step, meta)
        data = json.loads(result)
        
        assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_updates_timeline(self, mock_orch, ctx):
        """Met à jour la timeline."""
        step = {"path": "hello.py", "operation": "replace_body"}
        meta = {}
        
        await handle_ast_edit(mock_orch, ctx, step, meta)
        
        assert "timeline" in meta


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandleAstEditErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_missing_path(self, mock_orch, ctx):
        """Erreur si path manquant."""
        step = {"operation": "rename_symbol"}
        meta = {}
        
        result = await handle_ast_edit(mock_orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_missing_tools(self, ctx):
        """Erreur si tools manquants."""
        orch = MagicMock()
        orch.tools = None
        
        step = {"path": "hello.py"}
        meta = {}
        
        result = await handle_ast_edit(orch, ctx, step, meta)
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
        
        result = await handle_ast_edit(orch, ctx, step, meta)
        data = json.loads(result)
        
        assert "error" in data