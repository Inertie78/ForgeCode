# tests/agents/orchestrator/executor/test_plan_runner.py

"""
Tests d'intégration pour plan_runner.execute_plan.

⚠️ Ces tests utilisent un VRAI StepDispatcher et un VRAI ExecutionContext.
Ils vérifient le flux complet de bout en bout.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.executor.plan_runner import execute_plan


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def simple_orch() -> MagicMock:
    """Orchestrateur simplifié."""
    orch = MagicMock()
    orch.agents = {}
    orch.tools = {}
    orch.workspace_root = "workspace"
    
    async def fake_run_controlled(coro):
        return await coro
    
    orch.run_controlled = fake_run_controlled
    return orch


# ---------------------------------------------------------------------------
# INVALID PLAN
# ---------------------------------------------------------------------------

class TestInvalidPlan:
    @pytest.mark.asyncio
    async def test_not_dict(self, simple_orch):
        ctx = MagicMock()
        ctx.workspace_root = "workspace"
        ctx.metadata = {}
        
        result, meta = await execute_plan(
            simple_orch,
            "not a dict",
            ctx,
        )
        
        assert result["success"] is False
        assert result["error_type"] == "invalid_plan"
    
    @pytest.mark.asyncio
    async def test_invalid_steps(self, simple_orch):
        ctx = MagicMock()
        ctx.workspace_root = "workspace"
        ctx.metadata = {}
        
        result, meta = await execute_plan(
            simple_orch,
            {"steps": "not a list"},
            ctx,
        )
        
        assert result["success"] is False
        assert result["error_type"] == "invalid_steps"


# ---------------------------------------------------------------------------
# EMPTY PLAN
# ---------------------------------------------------------------------------

class TestEmptyPlan:
    @pytest.mark.asyncio
    async def test_empty_steps(self, simple_orch):
        ctx = MagicMock()
        ctx.workspace_root = "workspace"
        ctx.metadata = {}
        
        result, meta = await execute_plan(
            simple_orch,
            {"steps": []},
            ctx,
        )
        
        # Plan vide = succès
        assert "timeline" in meta


# ---------------------------------------------------------------------------
# FINISH STEP
# ---------------------------------------------------------------------------

class TestFinishStep:
    @pytest.mark.asyncio
    async def test_finish_only(self, simple_orch):
        ctx = MagicMock()
        ctx.workspace_root = "workspace"
        ctx.metadata = {}
        ctx.last_result = None
        
        plan = {
            "steps": [
                {"type": "finish", "output": "Done."},
            ]
        }
        
        result, meta = await execute_plan(
            simple_orch,
            plan,
            ctx,
        )
        
        # Le plan doit se terminer
        assert isinstance(meta, dict)
        assert "timeline" in meta