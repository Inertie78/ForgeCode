# tests/tools/project/project_summary/test_tool.py

"""Tests for ``ProjectSummaryTool``."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.tools.project.project_summary import ProjectSummaryTool


def _write(path: Path, content: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _make_project(root: Path) -> None:
    _write(root / "main.py", '"""Entry."""\n\ndef main():\n    pass\n')
    _write(root / "pkg" / "core.py", "class Thing:\n    pass\n")
    _write(root / "pkg" / "user.py", "from pkg import core\n")


# ─────────────────────────────────────────────────────────────────────
# Happy paths
# ─────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_run_markdown_default(tmp_path: Path) -> None:
    _make_project(tmp_path)
    result = await ProjectSummaryTool().run(root=str(tmp_path))

    assert result.success is True
    assert isinstance(result.output, str)
    assert result.output.startswith("# Project Summary:")
    assert result.metadata["format"] == "markdown"
    assert result.metadata["file_count"] == 3
    assert result.metadata["edges"] >= 1


@pytest.mark.asyncio
async def test_run_json(tmp_path: Path) -> None:
    _make_project(tmp_path)
    result = await ProjectSummaryTool().run(
        root=str(tmp_path), format="json",
    )

    assert result.success is True
    parsed = json.loads(result.output)
    assert parsed["file_count"] == 3
    assert result.metadata["format"] == "json"


@pytest.mark.asyncio
async def test_run_empty_project(tmp_path: Path) -> None:
    result = await ProjectSummaryTool().run(root=str(tmp_path))

    assert result.success is True
    assert result.metadata["file_count"] == 0
    assert result.metadata["edges"] == 0
    assert result.metadata["cycles"] == 0


@pytest.mark.asyncio
async def test_metadata_cycles_reported(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "import b\n")
    _write(tmp_path / "b.py", "import a\n")

    result = await ProjectSummaryTool().run(
        root=str(tmp_path), format="json",
    )

    assert result.success is True
    assert result.metadata["cycles"] == 1


# ─────────────────────────────────────────────────────────────────────
# Error paths
# ─────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_root_not_found_returns_error(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist"
    result = await ProjectSummaryTool().run(root=str(missing))

    assert result.success is False
    assert "not found" in (result.error or "").lower()


@pytest.mark.asyncio
async def test_invalid_format_returns_error(tmp_path: Path) -> None:
    _make_project(tmp_path)
    result = await ProjectSummaryTool().run(
        root=str(tmp_path), format="xml",
    )

    assert result.success is False
    assert "format" in (result.error or "").lower()


@pytest.mark.asyncio
async def test_default_root_is_workspace_relative() -> None:
    # Sanity: no argument -> uses "workspace" (relative to CWD).
    result = await ProjectSummaryTool().run()
    # Either works (workspace/ exists) or fails cleanly (not found).
    # Both are acceptable; the point is that it doesn't crash.
    assert isinstance(result.success, bool)

@pytest.mark.asyncio
async def test_dependencies_external_populated(tmp_path: Path) -> None:
    _write(tmp_path / "requirements.txt", "requests==2.31.0\nflask>=2.0\n")
    _write(tmp_path / "main.py", "pass\n")

    result = await ProjectSummaryTool().run(
        root=str(tmp_path), format="json",
    )

    assert result.success is True
    parsed = json.loads(result.output)
    assert "requests" in parsed["dependencies_external"]
    assert parsed["dependencies_external"]["requests"] == "2.31.0"


@pytest.mark.asyncio
async def test_dependencies_external_empty_when_no_manifest(
    tmp_path: Path,
) -> None:
    _write(tmp_path / "main.py", "pass\n")
    result = await ProjectSummaryTool().run(
        root=str(tmp_path), format="json",
    )
    parsed = json.loads(result.output)
    assert parsed["dependencies_external"] == {}
