# tests/e2e/test_scenario_ast_rename.py

"""E2E scenario: ``ast_edit rename_symbol`` rewrites sample.py.

Contract verified:
    An ``ast_edit`` step with ``operation=rename_symbol`` renames
    the function in the file on disk. ``ast_edit`` is intentionally
    excluded from ``read_injection._EDIT_TOOLS`` (see its docstring),
    so no ``read_file`` is injected before it.

If ``dispatch_ast_edit`` or the AST tool regresses, the file
keeps ``def foo`` and the test fails.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator

from ._fake_llm import PLANNER_PLAN_AST_RENAME


@pytest.mark.asyncio
async def test_ast_rename_renames_foo_to_bar(
    e2e_orchestrator: AgentOrchestrator,
    e2e_ctx,
    e2e_workspace: Path,
    e2e_fake_manager,
) -> None:
    """``ast_edit rename foo -> bar`` modifies sample.py on disk."""
    e2e_fake_manager.set_response(
        "planner", PLANNER_PLAN_AST_RENAME
    )
    e2e_ctx.user_input = "Rename the function foo to bar"

    _, meta = await e2e_orchestrator.handle_with_meta(e2e_ctx)

    content = (e2e_workspace / "sample.py").read_text(encoding="utf-8")

    assert "def bar" in content
    assert "def foo" not in content

    assert meta.get("rollback") is False
    assert meta.get("errors_detected") == 0

    verdict = e2e_ctx.metadata.get("reviewer_verdict")
    assert verdict is not None
    assert verdict.get("approve") is True
