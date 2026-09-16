# tests/agents/orchestrator/handlers/edit/test_tools_base.py

"""
Tests unitaires pour BaseEditTool.
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.edit.tools.base import (
    BaseEditTool,
    ValidationError,
)


# ---------------------------------------------------------------------------
# CONCRETE HANDLER POUR TESTS
# ---------------------------------------------------------------------------

class DummyHandler(BaseEditTool):
    """Handler minimaliste pour tester la base."""
    
    @property
    def tool_name(self) -> str:
        return "dummy"
    
    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        if not step.get("path"):
            return ValidationError("Missing 'path'")
        return None
    
    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {"path": step["path"]}
    
    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return f"[Dummy] {step['path']}"


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------

class TestBaseEditTool:
    """Tests pour BaseEditTool."""
    
    @pytest.mark.asyncio
    async def test_validation_error(self):
        """Retourne une erreur si validation échoue."""
        handler = DummyHandler()
        orch = MagicMock()
        step = {}  # Pas de path
        meta = {}
        
        result = await handler.run(orch, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_tools_unavailable(self):
        """Retourne une erreur si tools indisponibles."""
        handler = DummyHandler()
        orch = MagicMock()
        orch.tools = None
        step = {"path": "test"}
        meta = {}
        
        result = await handler.run(orch, step, meta)
        data = json.loads(result)
        
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_success_with_tool_result(self):
        """Formatte un ToolResult de succès."""
        handler = DummyHandler()
        
        tool = AsyncMock()
        tool.run.return_value = MagicMock(success=True, output="ok")
        
        orch = MagicMock()
        orch.tools = MagicMock()
        orch.tools.get.return_value = tool
        
        step = {"path": "test"}
        meta = {}
        
        result = await handler.run(orch, step, meta)
        data = json.loads(result)
        
        assert data["success"] is True