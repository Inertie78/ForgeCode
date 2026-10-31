# tests/cli/commands/test_summary.py

"""Tests for ``forge summary`` CLI command."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from forgecode.cli.commands.summary import summary


def _write(path: Path, content: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _make_project(root: Path) -> None:
    _write(root / "main.py", '"""Entry."""\n\ndef main():\n    pass\n')
    _write(root / "pkg" / "core.py", "class Thing:\n    pass\n")


# ─────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────

import typer

app = typer.Typer()
app.command(name="summary")(summary)
runner = CliRunner()


# ─────────────────────────────────────────────────────────────────────
# Happy paths
# ─────────────────────────────────────────────────────────────────────

def test_summary_markdown_stdout(tmp_path: Path) -> None:
    _make_project(tmp_path)
    result = runner.invoke(app, [str(tmp_path)])

    assert result.exit_code == 0
    assert result.stdout.startswith("# Project Summary:")


def test_summary_json_stdout(tmp_path: Path) -> None:
    _make_project(tmp_path)
    result = runner.invoke(app, [str(tmp_path), "--format", "json"])

    assert result.exit_code == 0
    parsed = json.loads(result.stdout)
    assert parsed["file_count"] == 2


def test_summary_writes_to_file(tmp_path: Path) -> None:
    _make_project(tmp_path)
    out = tmp_path / "out.md"
    result = runner.invoke(app, [str(tmp_path), "-o", str(out)])

    assert result.exit_code == 0
    assert out.exists()
    assert out.read_text(encoding="utf-8").startswith("# Project Summary:")


# ─────────────────────────────────────────────────────────────────────
# Error paths
# ─────────────────────────────────────────────────────────────────────

def test_summary_missing_root(tmp_path: Path) -> None:
    missing = tmp_path / "nope"
    result = runner.invoke(app, [str(missing)])

    assert result.exit_code == 1
    assert "not found" in result.stderr.lower()


def test_summary_invalid_format(tmp_path: Path) -> None:
    result = runner.invoke(app, [str(tmp_path), "--format", "xml"])

    # Typer rejette l'enum avant d'atteindre notre code.
    assert result.exit_code != 0
