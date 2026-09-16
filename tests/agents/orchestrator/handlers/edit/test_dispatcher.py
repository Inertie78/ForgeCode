# tests/agents/orchestrator/handlers/edit/test_dispatcher.py

"""
Tests unitaires pour dispatcher.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.edit.dispatcher import (
    dispatch_edit,
)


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

class TestDispatchEditSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_dispatches_to_correct_handler(self, mock_orch):
        """Route vers le bon handler."""
        step = {"tool": "write_file", "path": "test.txt"}
        meta = {}
        
        result = await dispatch_edit(mock_orch, step, meta)
        
        data = json.loads(result)
        assert data["success"] is True


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestDispatchEditErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_missing_tool(self, mock_orch):
        """Erreur si tool manquant."""
        step = {"path": "test.txt"}
        meta = {}
        
        result = await dispatch_edit(mock_orch, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_unknown_tool(self, mock_orch):
        """Erreur si tool inconnu."""
        step = {"tool": "unknown_tool"}
        meta = {}
        
        result = await dispatch_edit(mock_orch, step, meta)
        data = json.loads(result)
        
        assert "error" in data
        assert "unknown_tool" in data["error"]