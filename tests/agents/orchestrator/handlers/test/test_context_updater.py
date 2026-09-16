# tests/agents/orchestrator/handlers/test/test_context_updater.py

"""
Tests unitaires pour context_updater.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.handlers.test.context_updater import (
    update_after_execution,
)
from tools.base_tool import ToolResult


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def ctx():
    """Contexte mocké."""
    ctx = MagicMock()
    ctx.metadata = {}
    return ctx


@pytest.fixture
def meta():
    """Métadonnées vides."""
    return {}


# ---------------------------------------------------------------------------
# META CASES
# ---------------------------------------------------------------------------

class TestUpdateMeta:
    """Tests pour la mise à jour de meta."""
    
    def test_adds_timeline(self, ctx, meta):
        """Ajoute une entrée timeline."""
        result = {"output": "ok"}
        
        update_after_execution(ctx, meta, result)
        
        assert "timeline" in meta
        assert "[Test] Test tool executed" in meta["timeline"]
    
    def test_sets_test_result(self, ctx, meta):
        """Stocke le résultat dans meta."""
        result = {"output": "ok"}
        
        update_after_execution(ctx, meta, result)
        
        assert meta["test_result"] is result


# ---------------------------------------------------------------------------
# CTX CASES
# ---------------------------------------------------------------------------

class TestUpdateContext:
    """Tests pour la mise à jour de ctx."""
    
    def test_from_tool_result_output(self, ctx, meta):
        """Met à jour ctx depuis ToolResult.output."""
        result = ToolResult(
            success=True,
            output="test output",
        )
        
        update_after_execution(ctx, meta, result)
        
        assert ctx.metadata["test_output"] == "test output"
    
    def test_from_tool_result_error(self, ctx, meta):
        """Met à jour ctx depuis ToolResult.error."""
        result = ToolResult(
            success=False,
            error="test error",
        )
        
        update_after_execution(ctx, meta, result)
        
        assert ctx.metadata["last_error"] == "test error"
    
    def test_from_dict_output(self, ctx, meta):
        """Met à jour ctx depuis un dict output."""
        result = {"output": "dict output"}
        
        update_after_execution(ctx, meta, result)
        
        assert ctx.metadata["test_output"] == "dict output"
    
    def test_from_dict_error(self, ctx, meta):
        """Met à jour ctx depuis un dict error."""
        result = {"error": "dict error"}
        
        update_after_execution(ctx, meta, result)
        
        assert ctx.metadata["last_error"] == "dict error"
    
    def test_none_ctx(self, meta):
        """Ne crash pas si ctx=None."""
        result = {"output": "ok"}
        
        update_after_execution(None, meta, result)
        
        assert meta["test_result"] is result
    
    def test_ctx_without_metadata_attr(self, meta):
        """Ne crash pas si ctx n'a pas d'attribut metadata."""
        ctx = MagicMock(spec=[])  # Pas d'attribut metadata
        result = {"output": "ok"}
        
        update_after_execution(ctx, meta, result)
        
        assert meta["test_result"] is result