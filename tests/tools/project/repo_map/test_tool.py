# tests/tools/project/repo_map/test_tool.py

"""Tests du RepoMapTool."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.tools.project.repo_map import RepoMapTool


def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _mini_project(tmp_path: Path) -> Path:
    _write(
        tmp_path / "a.py",
        "def foo():\n"
        "    return 1\n",
    )
    return tmp_path


@pytest.mark.asyncio
async def test_tool_text_format(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    tool = RepoMapTool()
    result = await tool.run(root=str(root))
    assert result.success
    assert isinstance(result.output, str)
    assert "Repo Map" in result.output


@pytest.mark.asyncio
async def test_tool_json_format(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    tool = RepoMapTool()
    result = await tool.run(root=str(root), format="json")
    assert result.success
    parsed = json.loads(result.output)
    assert "root" in parsed
    assert "files_included" in parsed


@pytest.mark.asyncio
async def test_tool_invalid_format(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    tool = RepoMapTool()
    result = await tool.run(root=str(root), format="xml")
    assert not result.success
    assert "Invalid 'format'" in (result.error or "")


@pytest.mark.asyncio
async def test_tool_invalid_budget(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    tool = RepoMapTool()
    result = await tool.run(root=str(root), budget_tokens=0)
    assert not result.success
    assert "Invalid 'budget_tokens'" in (result.error or "")


@pytest.mark.asyncio
async def test_tool_missing_root(tmp_path: Path) -> None:
    tool = RepoMapTool()
    result = await tool.run(root=str(tmp_path / "nope"))
    assert not result.success
    assert "not found" in (result.error or "").lower()


@pytest.mark.asyncio
async def test_tool_metadata(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    tool = RepoMapTool()
    result = await tool.run(root=str(root))
    assert result.success
    assert "tokens_used" in result.metadata
    assert "files_included" in result.metadata
