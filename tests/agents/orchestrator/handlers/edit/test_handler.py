# tests/agents/orchestrator/handlers/edit/test_handler.py

"""
Tests d'intégration pour handle_edit.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.edit import handle_edit


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    """Orchestrateur avec tools mockés."""
    tool = AsyncMock()
    tool.run.return_value = MagicMock(success=True, output=None)
    
    orch = MagicMock()
    orch.tools = MagicMock()
    orch.tools.get.return_value = tool
    
    return orch


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandleEditSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_write_file(self, mock_orch):
        """Route vers write_file."""
        step = {
            "tool": "write_file",
            "path": "test.txt",
            "new_content": "Hello",
        }
        meta = {}
        
        result = await handle_edit(mock_orch, step, meta)
        data = json.loads(result)
        
        assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_delete_file(self, mock_orch):
        """Route vers delete_file."""
        step = {"tool": "delete_file", "path": "test.txt"}
        meta = {}
        
        result = await handle_edit(mock_orch, step, meta)
        data = json.loads(result)
        
        assert data["success"] is True


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandleEditErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_missing_tool(self, mock_orch):
        """Erreur si tool manquant."""
        step = {}
        meta = {}
        
        result = await handle_edit(mock_orch, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_unknown_tool(self, mock_orch):
        """Erreur si tool inconnu."""
        step = {"tool": "unknown_tool"}
        meta = {}
        
        result = await handle_edit(mock_orch, step, meta)
        data = json.loads(result)
        
        assert "error" in data