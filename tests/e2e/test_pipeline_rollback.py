# tests/e2e/test_pipeline_rollback.py

"""Tests e2e pour le rollback du pipeline."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_pipeline_rollback_on_invalid_ast(
    orch,
    ctx,
    tmp_path,
):
    """
    Vérifie qu'un échec d'ast_edit (forcé) stoppe le plan
    et restaure le workspace à son état initial.

    Comportement attendu (cf. edit_failure.py) :
      - edit échoue → rollback → arrêt immédiat du plan
      - pas de review, pas de debugger, pas de retry
      - le fichier est restauré (rollback)
    """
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
    assert meta["debugger_fix_applied"] is False
    assert result.get("execution_stopped") is True

    # ------------------------------------------------------------------
    # FINAL STATE — le workspace est restauré
    # ------------------------------------------------------------------

    final_content = file_path.read_text(
        encoding="utf-8",
    )

    # Rollback : le fichier doit être restauré à son état initial
    assert "def foo" in final_content
    assert "def bar" not in final_content
