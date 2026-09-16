# tests/e2e/test_pipeline_rollback.py

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_pipeline_rollback_on_invalid_ast(
    orch,
    ctx,
    tmp_path,
):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "def foo():\n"
        "    return 1\n",
        encoding="utf-8",
    )

    ctx.user_input = (
        "Renommer foo en bar mais provoquer une erreur"
    )
    ctx.workspace_root = str(tmp_path)
    ctx.force_ast_error = True

    result, meta = await orch.handle(ctx)

    # ------------------------------------------------------------------
    # PIPELINE / ROLLBACK
    # ------------------------------------------------------------------

    assert meta["rollback"] is True
    assert meta["errors_detected"] > 0
    assert meta["debugger_fix_applied"] is True
    assert meta["retry_count"] >= 1

    # ------------------------------------------------------------------
    # FINAL STATE
    # ------------------------------------------------------------------

    final_content = file_path.read_text(
        encoding="utf-8",
    )

    assert "def bar" in final_content
    assert "def foo" not in final_content
