# tests/agents/orchestrator/planner_flow/test_iteration_run_tests.py

"""Tests d'intégration : _prepare_iteration_plan injecte run_tests."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from forgecode.agents.orchestrator.planner_flow import iteration as iteration_mod


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_orch() -> Any:
    orch = MagicMock()
    orch.config = MagicMock()
    orch.config.workspace_root = "/tmp/ws"
    orch.event_bus = None
    return orch


def _make_ctx() -> Any:
    ctx = MagicMock()
    ctx.user_input = "create hello.py"
    ctx.workspace_root = "/tmp/ws"
    ctx.metadata = {}
    return ctx


def _base_meta() -> dict[str, Any]:
    return {"timeline": []}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestPrepareIterationPlanRunTests:
    async def test_write_file_plan_gets_run_tests(self) -> None:
        plan = {
            "objective": "create hello.py",
            "steps": [
                {
                    "type": "edit",
                    "tool": "write_file",
                    "path": "test_hello.py",
                    "description": "write test_hello.py",
                },
                {"type": "finish"},
            ],
            "is_complete": True,
        }

        orch = _make_orch()
        ctx = _make_ctx()
        meta = _base_meta()

        with (
            patch.object(
                iteration_mod,
                "maybe_run_architect",
                new=AsyncMock(),
            ),
            patch.object(
                iteration_mod,
                "prepare_plan",
                return_value=(plan, None),
            ),
            patch.object(
                iteration_mod,
                "plan_has_analysis_step",
                return_value=False,
            ),
        ):
            prepared, error = await iteration_mod._prepare_iteration_plan(
                orch, ctx, plan, meta
            )

        assert error is None
        assert prepared is not None
        tools = [s.get("tool") for s in prepared["steps"]]
        assert "run_tests" in tools

    async def test_read_only_plan_no_run_tests(self) -> None:
        plan = {
            "objective": "read hello.py",
            "steps": [
                {
                    "type": "read",
                    "tool": "read_file",
                    "path": "hello.py",
                },
                {"type": "finish"},
            ],
            "is_complete": True,
        }
        orch = _make_orch()
        ctx = _make_ctx()
        meta = _base_meta()

        with (
            patch.object(
                iteration_mod,
                "maybe_run_architect",
                new=AsyncMock(),
            ),
            patch.object(
                iteration_mod,
                "prepare_plan",
                return_value=(plan, None),
            ),
            patch.object(
                iteration_mod,
                "plan_has_analysis_step",
                return_value=False,
            ),
        ):
            prepared, error = await iteration_mod._prepare_iteration_plan(
                orch, ctx, plan, meta
            )

        assert error is None
        assert prepared is not None
        tools = [s.get("tool") for s in prepared["steps"]]
        assert "run_tests" not in tools
