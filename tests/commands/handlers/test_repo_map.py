# tests/commands/handlers/test_repo_map.py

"""Tests du handler CLI repo-map."""

from __future__ import annotations

from pathlib import Path

from forgecode.commands.adapters import CliContext
from forgecode.commands.handlers.repo_map import repo_map_handler


def _ctx() -> tuple[CliContext, list[str]]:
    """Retourne un CliContext + la liste des rendus (pattern summary)."""
    rendered: list[str] = []
    return CliContext(echo=rendered.append), rendered


def _mini_project(tmp_path: Path) -> Path:
    (tmp_path / "a.py").write_text(
        "def foo():\n    return 1\n", encoding="utf-8"
    )
    return tmp_path


def test_handler_text(tmp_path: Path) -> None:
    ctx, rendered = _ctx()
    repo_map_handler(ctx, str(tmp_path))
    assert "Repo Map" in rendered[0]


def test_handler_json(tmp_path: Path) -> None:
    ctx, rendered = _ctx()
    repo_map_handler(ctx, f"{tmp_path} --format json")
    assert '"root"' in rendered[0]


def test_handler_invalid_format(tmp_path: Path) -> None:
    ctx, rendered = _ctx()
    repo_map_handler(ctx, f"{tmp_path} --format xml")
    assert "format invalide" in rendered[0]


def test_handler_invalid_budget(tmp_path: Path) -> None:
    ctx, rendered = _ctx()
    repo_map_handler(ctx, f"{tmp_path} --budget 0")
    assert "budget invalide" in rendered[0]


def test_handler_output_file(tmp_path: Path) -> None:
    out = tmp_path / "rm.txt"
    ctx, rendered = _ctx()
    repo_map_handler(ctx, f"{tmp_path} --output {out}")
    assert out.exists()
    assert "Repo Map" in out.read_text(encoding="utf-8")
    assert "repo map écrit dans" in rendered[0]
