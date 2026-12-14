# tests/commands/handlers/test_summary.py

"""Tests du handler summary (CLI only)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from forgecode.commands.adapters import CliContext
from forgecode.commands.handlers.summary import summary_handler


def _ctx() -> tuple[CliContext, list[str]]:
    rendered: list[str] = []
    return CliContext(echo=rendered.append), rendered


def test_summary_usage_format_invalid(tmp_path: Path) -> None:
    """Format invalide → message d'erreur."""
    ctx, rendered = _ctx()
    summary_handler(ctx, f"{tmp_path} --format xml")
    assert "format invalide" in rendered[0]


def test_summary_renders_markdown(tmp_path: Path) -> None:
    """Format markdown → rendu."""
    (tmp_path / "hello.py").write_text("print('hello')\n")
    ctx, rendered = _ctx()
    with patch(
        "forgecode.core.indexer.build_project_summary",
        return_value={"files": ["hello.py"]},
    ), patch(
        "forgecode.core.indexer.render_markdown",
        return_value="# Résumé\n",
    ):
        summary_handler(ctx, str(tmp_path))
    assert "# Résumé" in rendered[0]


def test_summary_writes_file(tmp_path: Path) -> None:
    """--output FILE → écrit le fichier."""
    out = tmp_path / "out.md"
    ctx, rendered = _ctx()
    with patch(
        "forgecode.core.indexer.build_project_summary",
        return_value={"files": []},
    ), patch(
        "forgecode.core.indexer.render_markdown",
        return_value="# Résumé\n",
    ):
        summary_handler(ctx, f"{tmp_path} --output {out}")
    assert out.read_text() == "# Résumé\n"
    assert "écrit dans" in rendered[0]
