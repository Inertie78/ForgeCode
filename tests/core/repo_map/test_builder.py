# tests/core/repo_map/test_builder.py

"""Tests du RepoMapBuilder."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.core.repo_map.builder import RepoMapBuilder


def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _mini_project(tmp_path: Path) -> Path:
    """Projet minimal : a.py importe b.py, b.py définit helper()."""
    _write(
        tmp_path / "a.py",
        "from b import helper\n\n"
        "def caller():\n"
        "    helper()\n",
    )
    _write(
        tmp_path / "b.py",
        "def helper():\n"
        "    return 42\n",
    )
    return tmp_path


def test_build_on_empty_project(tmp_path: Path) -> None:
    rm = RepoMapBuilder(str(tmp_path)).build()
    assert rm.files_included == ()
    assert rm.files_dropped == ()
    assert rm.tokens_used == 0


def test_build_on_mini_project(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    rm = RepoMapBuilder(str(root)).build()
    # Les deux fichiers doivent être dans le graphe (included ou dropped).
    assert rm.files_total >= 2
    included_or_dropped = set(rm.files_included) | set(rm.files_dropped)
    assert "a.py" in included_or_dropped
    assert "b.py" in included_or_dropped


def test_build_includes_symbols(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    rm = RepoMapBuilder(str(root)).build()
    # Au moins un symbole doit être inclus (caller ou helper).
    names = [s.name for s in rm.symbols]
    assert "caller" in names or "helper" in names


def test_build_respects_budget(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    rm = RepoMapBuilder(str(root), budget_tokens=5).build()
    assert rm.tokens_used <= rm.tokens_budget


def test_build_fail_safe_on_bad_root() -> None:
    # Root inexistante : le builder ne lève pas, retourne une map vide.
    rm = RepoMapBuilder("/nonexistent/path/xyz").build()
    assert rm.files_included == ()
    assert rm.files_total == 0


def test_build_scores_deterministic(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    rm1 = RepoMapBuilder(str(root)).build()
    rm2 = RepoMapBuilder(str(root)).build()
    assert rm1.pagerank_scores == rm2.pagerank_scores
    assert rm1.files_included == rm2.files_included


@pytest.mark.asyncio
async def test_build_async_matches_sync(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    rm_sync = RepoMapBuilder(str(root)).build()
    rm_async = await RepoMapBuilder(str(root)).build_async()
    assert rm_sync.files_included == rm_async.files_included
    assert rm_sync.pagerank_scores == rm_async.pagerank_scores
