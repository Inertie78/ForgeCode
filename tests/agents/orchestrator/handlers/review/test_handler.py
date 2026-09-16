# tests/agents/orchestrator/handlers/review/test_handler.py

"""
Tests d'intégration pour handle_review.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.review import handle_review


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    """Orchestrateur avec reviewer mocké."""
    agent = AsyncMock()
    agent.run.return_value = {"approve": True, "issues": []}
    
    orch = MagicMock()
    orch.agents = {"reviewer": agent}
    
    return orch


@pytest.fixture
def ctx():
    """Contexte mocké."""
    ctx = MagicMock()
    ctx.metadata = {}
    return ctx


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandleReviewSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_returns_json(self, mock_orch, ctx):
        """Retourne une chaîne JSON."""
        step = {}
        meta = {}
        
        result = await handle_review(mock_orch, ctx, step, meta)
        data = json.loads(result)
        
        assert data["approve"] is True
    
    @pytest.mark.asyncio
    async def test_updates_meta(self, mock_orch, ctx):
        """Met à jour meta."""
        step = {}
        meta = {}
        
        await handle_review(mock_orch, ctx, step, meta)
        
        assert "timeline" in meta
        assert "review" in meta
    
    @pytest.mark.asyncio
    async def test_exposes_verdict(self, mock_orch, ctx):
        """Expose le verdict dans ctx.metadata."""
        step = {}
        meta = {}
        
        await handle_review(mock_orch, ctx, step, meta)
        
        assert "reviewer_verdict" in ctx.metadata