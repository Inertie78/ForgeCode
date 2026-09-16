# tests/agents/orchestrator/handlers/edit/test_tools_path_only.py

"""
Tests pour les handlers "path only" :
    - delete_file
    - create_directory
    - summarize_project
    - analyze_dependencies
    - generate_architecture
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.edit.tools.delete_file import (
    DeleteFileHandler,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    """Orchestrateur avec tool mocké."""
    tool = AsyncMock()
    tool.run.return_value = MagicMock(success=True, output=None)
    
    orch = MagicMock()
    orch.tools = MagicMock()
    orch.tools.get.return_value = tool
    
    return orch


# ---------------------------------------------------------------------------
# DELETE FILE
# ---------------------------------------------------------------------------

class TestDeleteFileHandler:
    """Tests pour DeleteFileHandler."""
    
    @pytest.mark.asyncio
    async def test_success(self, mock_orch):
        """Succès si path valide."""
        handler = DeleteFileHandler()
        step = {"path": "test.txt"}
        meta = {}
        
        result = await handler.run(mock_orch, step, meta)
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["path"] == "test.txt"
    
    @pytest.mark.asyncio
    async def test_missing_path(self, mock_orch):
        """Erreur si path manquant."""
        handler = DeleteFileHandler()
        step = {}
        meta = {}
        
        result = await handler.run(mock_orch, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_timeline_updated(self, mock_orch):
        """La timeline est mise à jour."""
        handler = DeleteFileHandler()
        step = {"path": "test.txt"}
        meta = {}
        
        await handler.run(mock_orch, step, meta)
        
        assert "timeline" in meta
        assert "test.txt" in meta["timeline"][0]