# tests/core/indexer/test_project_summary.py

"""Tests for ``ProjectSummary`` and its renderers."""

from __future__ import annotations

import os

import dataclasses
import json
from pathlib import Path

import pytest

from forgecode.core.indexer import (
    ProjectSummary,
    build_project_summary,
    build_project_summary_with_analyses,
    render_json,
    render_markdown,
)


# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────

def _write(path: Path, content: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _simple_project(root: Path) -> None:
    _write(root / "main.py", '"""Entry."""\n\ndef main():\n    pass\n')
    _write(root / "pkg" / "core.py", "def helper():\n    pass\n\nclass Thing:\n    pass\n")
    _write(root / "pkg" / "user.py", "from pkg import core\n")
    _write(root / "README.md", "# ignored\n")


# ─────────────────────────────────────────────────────────────────────
# build_project_summary
# ─────────────────────────────────────────────────────────────────────

def test_empty_project_summary_is_consistent(tmp_path: Path) -> None:
    summary = build_project_summary(str(tmp_path))

    assert isinstance(summary, ProjectSummary)
    assert summary.root == str(tmp_path)
    assert summary.file_count == 0
    assert summary.languages == {}
    assert summary.entry_points == ()
    assert summary.dependencies_internal.nodes == ()
    assert summary.dependencies_internal.edges == ()
    assert summary.dependencies_internal.cycles == ()
    assert summary.dependencies_external == {}
    assert summary.top_classes == ()
    assert summary.top_functions == ()


def test_simple_project_counts(tmp_path: Path) -> None:
    _simple_project(tmp_path)
    summary = build_project_summary(str(tmp_path))

    # 3 Python files (README.md filtered out by ProjectScanner)
    assert summary.file_count == 3
    assert summary.languages == {"python": 3}
    assert "main.py" in summary.entry_points
    # Internal edge pkg/user.py -> pkg/core.py
    assert ("pkg/user.py", "pkg/core.py") in summary.dependencies_internal.edges
    # Top symbols
    assert "Thing" in summary.top_classes
    assert "helper" in summary.top_functions
    assert "main" in summary.top_functions


# ─────────────────────────────────────────────────────────────────────
# Renderers
# ─────────────────────────────────────────────────────────────────────

def test_render_markdown_structure(tmp_path: Path) -> None:
    _simple_project(tmp_path)
    md = render_markdown(build_project_summary(str(tmp_path)))

    assert md.startswith("# Project Summary:")
    for section in (
        "## Overview",
        "## Entry points",
        "## Internal dependencies",
        "## External dependencies",
        "## Top classes",
        "## Top functions",
    ):
        assert section in md
    assert "`pkg/user.py` → `pkg/core.py`" in md


def test_render_json_is_valid_and_deterministic(tmp_path: Path) -> None:
    _simple_project(tmp_path)
    summary = build_project_summary(str(tmp_path))
    payload_a = render_json(summary)
    payload_b = render_json(summary)

    assert payload_a == payload_b
    parsed = json.loads(payload_a)
    assert parsed["file_count"] == 3
    assert parsed["languages"] == {"python": 3}
    assert isinstance(parsed["dependencies_internal"]["edges"], list)
    assert isinstance(parsed["top_functions"], list)


def test_render_markdown_empty_project(tmp_path: Path) -> None:
    md = render_markdown(build_project_summary(str(tmp_path)))

    assert "_None detected._" in md
    assert "_No internal edges._" in md
    assert "_Not wired in v1" in md


# ─────────────────────────────────────────────────────────────────────
# Immutability
# ─────────────────────────────────────────────────────────────────────

def test_project_summary_is_frozen(tmp_path: Path) -> None:
    summary = build_project_summary(str(tmp_path))

    assert dataclasses.is_dataclass(summary)
    assert summary.__dataclass_params__.frozen is True  # type: ignore[attr-defined]

@pytest.mark.asyncio
async def test_build_project_summary_async_with_provider(
    tmp_path: Path,
) -> None:
    from forgecode.core.indexer import build_project_summary_async

    _simple_project(tmp_path)

    async def fake_provider(root: str) -> dict[str, str]:
        return {"requests": "2.31.0"}

    summary = await build_project_summary_async(
        str(tmp_path), deps_provider=fake_provider,
    )

    assert summary.dependencies_external == {"requests": "2.31.0"}


@pytest.mark.asyncio
async def test_build_project_summary_async_without_provider(
    tmp_path: Path,
) -> None:
    from forgecode.core.indexer import build_project_summary_async

    _simple_project(tmp_path)
    summary = await build_project_summary_async(str(tmp_path))
    assert summary.dependencies_external == {}

# ─────────────────────────────────────────────────────────────────────
# build_project_summary_with_analyses
# ─────────────────────────────────────────────────────────────────────

def test_with_analyses_returns_same_summary(tmp_path: Path) -> None:
    """Le summary est identique à build_project_summary (même passe)."""
    _simple_project(tmp_path)
    summary_only = build_project_summary(str(tmp_path))
    summary_with, analyses = build_project_summary_with_analyses(
        str(tmp_path)
    )
    assert summary_with == summary_only
    assert analyses  # non vide sur ce projet


def test_with_analyses_paths_are_relative(tmp_path: Path) -> None:
    """Les chemins des analyses sont root-relative (contrat repo_map)."""
    _simple_project(tmp_path)
    _, analyses = build_project_summary_with_analyses(str(tmp_path))
    for analysis in analyses:
        assert not os.path.isabs(analysis.path)
        assert not analysis.path.startswith(str(tmp_path))


def test_with_analyses_on_empty_project(tmp_path: Path) -> None:
    """Projet vide : summary vide, analyses vides."""
    summary, analyses = build_project_summary_with_analyses(str(tmp_path))
    assert summary.file_count == 0
    assert analyses == []


def test_with_analyses_contains_expected_files(tmp_path: Path) -> None:
    """Les analyses contiennent les .py du projet (pas les .md)."""
    _simple_project(tmp_path)
    _, analyses = build_project_summary_with_analyses(str(tmp_path))
    paths = {a.path for a in analyses}
    assert "main.py" in paths
    assert "pkg/core.py" in paths
    assert "pkg/user.py" in paths
    assert "README.md" not in paths
