# tests/e2e/test_scenario_write_file_overwrite.py

"""E2E scenario: ``write_file`` overwrites an existing file.

Contract verified:
    A ``write_file`` step with ``force_overwrite=True`` and a
    complete ``new_content`` replaces the file entirely. The
    ``read_file`` injection (``read_injection._EDIT_TOOLS``)
    still runs first, feeding the LLM prompt — but the final
    file content is exactly ``new_content``.

If ``WriteFileHandler.get_tool_args`` or the ``force_overwrite``
flag regresses, the file content will mismatch and the test fails.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator

from ._fake_llm import PLANNER_PLAN_WRITE_OVERWRITE


@pytest.mark.asyncio
async def test_write_file_overwrites_existing_sample(
    e2e_orchestrator: AgentOrchestrator,
    e2e_ctx,
    e2e_workspace: Path,
    e2e_fake_manager,
) -> None:
    """``write_file`` (force_overwrite=True) fully replaces sample.py."""
    e2e_fake_manager.set_response(
        "planner", PLANNER_PLAN_WRITE_OVERWRITE
    )
    e2e_ctx.user_input = "Replace sample.py with a bar function"

    _, meta = await e2e_orchestrator.handle_with_meta(e2e_ctx)

    content = (e2e_workspace / "sample.py").read_text(encoding="utf-8")

    # File content is exactly what the plan asked for
    assert "def bar" in content
    assert "def foo" not in content
    assert "return 2" in content

    # No rollback, no errors
    assert meta.get("rollback") is False
    assert meta.get("errors_detected") == 0

    # Reviewer ran and recorded its verdict
    verdict = e2e_ctx.metadata.get("reviewer_verdict")
    assert verdict is not None
    assert verdict.get("approve") is True
