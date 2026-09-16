# tests/agents/specialized/planner/test_agent.py

"""Tests pour agent.py (PlannerAgent)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.specialized.planner.agent import PlannerAgent


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_agent(mock_llm, mock_context_manager):
    """PlannerAgent avec mocks."""
    with patch(
        "agents.specialized.planner.agent.get_settings"
    ), patch(
        "agents.specialized.planner.agent.PromptLoader"
    ) as mock_loader:
        mock_loader.return_value.load.return_value = "system prompt"
        
        agent = PlannerAgent(
            llm=mock_llm,
            tools=MagicMock(),
            memory=MagicMock(),
            context_manager=mock_context_manager,
        )
        
        return agent


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------

class TestEmptyPlan:
    def test_empty_plan(self, mock_agent):
        result = mock_agent._empty_plan("my goal")
        
        assert result == {"goal": "my goal", "steps": []}


class TestRun:
    @pytest.mark.asyncio
    async def test_run_no_llm(self, mock_agent, mock_ctx):
        mock_agent.llm = None
        
        result = await mock_agent.run(mock_ctx)
        
        assert result == {"goal": mock_ctx.user_input, "steps": []}
    
    @pytest.mark.asyncio
    async def test_run_with_llm(self, mock_agent, mock_ctx):
        mock_ctx.orchestrator = None
        mock_ctx.data = {"failure_history": []}
        
        result = await mock_agent.run(mock_ctx)
        
        # Doit avoir un plan valide
        assert "goal" in result
        assert "steps" in result


class TestGenerateRawPlan:
    @pytest.mark.asyncio
    async def test_empty_response(self, mock_agent, mock_ctx):
        response = MagicMock()
        response.text = ""
        mock_agent.llm.complete = AsyncMock(return_value=response)
        
        result = await mock_agent._generate_raw_plan(
            mock_ctx, [], "- a.py",
        )
        
        assert result == {"goal": mock_ctx.user_input, "steps": []}
    
    @pytest.mark.asyncio
    async def test_llm_exception(self, mock_agent, mock_ctx):
        mock_agent.llm.complete = AsyncMock(
            side_effect=RuntimeError("boom")
        )
        
        result = await mock_agent._generate_raw_plan(
            mock_ctx, [], "- a.py",
        )
        
        assert result == {"goal": mock_ctx.user_input, "steps": []}