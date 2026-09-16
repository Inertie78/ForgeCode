# tests/agents/orchestrator/handlers/analysis/test_handler.py

"""
Tests d'intégration pour handle_analysis.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.handlers.analysis import handle_analysis


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    """Orchestrateur avec un AnalysisAgent mocké."""
    agent = AsyncMock()
    agent.run.return_value = {"analysis": "result text"}
    
    orch = MagicMock()
    orch.agents = {"analysis": agent}
    orch.analysis = agent
    
    return orch


@pytest.fixture
def ctx():
    """Contexte mocké."""
    ctx = MagicMock()
    ctx.user_input = "original"
    ctx.metadata = {}
    return ctx


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandleAnalysisSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_returns_analysis(self, mock_orch, ctx):
        """Retourne le résultat de l'agent."""
        step = {"type": "analysis", "content": "hello"}
        meta = {}
        
        result = await handle_analysis(mock_orch, ctx, step, meta)
        
        assert result == {"analysis": "result text"}
    
    @pytest.mark.asyncio
    async def test_restores_user_input(self, mock_orch, ctx):
        """Restaure le user_input après exécution."""
        step = {"type": "analysis", "content": "hello"}
        meta = {}
        
        await handle_analysis(mock_orch, ctx, step, meta)
        
        assert ctx.user_input == "original"
    
    @pytest.mark.asyncio
    async def test_updates_meta(self, mock_orch, ctx):
        """Met à jour les métadonnées."""
        step = {"type": "analysis", "content": "hello"}
        meta = {}
        
        await handle_analysis(mock_orch, ctx, step, meta)
        
        assert "timeline" in meta
        assert meta["last_analysis_input"] == "hello"


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandleAnalysisErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_invalid_step_type(self, mock_orch, ctx):
        """Rejette un step de type incorrect."""
        step = {"type": "edit", "content": "hello"}
        meta = {}
        
        with pytest.raises(ValueError):
            await handle_analysis(mock_orch, ctx, step, meta)
    
    @pytest.mark.asyncio
    async def test_agent_returns_plan(self, ctx):
        """Rejette si l'agent retourne un plan."""
        agent = AsyncMock()
        agent.run.return_value = {"goal": "...", "steps": []}
        
        orch = MagicMock()
        orch.agents = {"analysis": agent}
        
        step = {"type": "analysis", "content": "hello"}
        meta = {}
        
        with pytest.raises(RuntimeError, match="returned a plan"):
            await handle_analysis(orch, ctx, step, meta)