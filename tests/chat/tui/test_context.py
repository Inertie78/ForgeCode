# tests/chat/tui/test_context.py

"""Tests de ``collect_context`` (P2.1)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from forgecode.chat.tui import context as ctx_mod
from forgecode.chat.tui.context import (
    ContextSnapshot,
    _clear_cache,
    _count_failed_tests,
    _count_workspace_files,
    _git_info,
    collect_context,
)


@pytest.fixture(autouse=True)
def _reset_cache() -> None:
    """Reset le cache avant chaque test."""
    _clear_cache()


# --- _count_workspace_files ---


def test_count_workspace_files_empty(tmp_path: Path) -> None:
    total, langs = _count_workspace_files(tmp_path)
    assert total == 0
    assert langs == {}


def test_count_workspace_files_with_python(tmp_path: Path) -> None:
    (tmp_path / "hello.py").write_text("print()")
    (tmp_path / "world.py").write_text("print()")
    (tmp_path / "README.md").write_text("# Hello")
    total, langs = _count_workspace_files(tmp_path)
    assert total == 3
    assert langs == {"python": 2, "markdown": 1}


def test_count_workspace_files_skips_hidden(tmp_path: Path) -> None:
    (tmp_path / ".hidden.py").write_text("x")
    (tmp_path / "visible.py").write_text("x")
    total, _ = _count_workspace_files(tmp_path)
    assert total == 1


# --- _git_info ---


def test_git_info_outside_repo(tmp_path: Path) -> None:
    branch, modified = _git_info()
    # Peut retourner (None, 0) ou une branche selon le CWD
    assert isinstance(branch, (str, type(None)))
    assert isinstance(modified, int)


def test_git_info_handles_timeout() -> None:
    with patch(
        "subprocess.check_output",
        side_effect=subprocess.TimeoutExpired(["git"], 2),
    ):
        branch, modified = _git_info()
    assert branch is None
    assert modified == 0


# --- _count_failed_tests ---


def test_count_failed_tests_no_cache(tmp_path: Path) -> None:
    assert _count_failed_tests(tmp_path) == 0


def test_count_failed_tests_with_cache(tmp_path: Path) -> None:
    cache_dir = tmp_path / ".pytest_cache" / "v" / "cache"
    cache_dir.mkdir(parents=True)
    (cache_dir / "lastfailed").write_text(
        json.dumps({"test_a": True, "test_b": True})
    )
    assert _count_failed_tests(tmp_path) == 2


# --- collect_context ---


async def test_collect_context_returns_snapshot(tmp_path: Path) -> None:
    (tmp_path / "hello.py").write_text("x")
    snapshot = await collect_context(tmp_path)
    assert isinstance(snapshot, ContextSnapshot)
    assert snapshot.workspace_files >= 1
    assert "python" in snapshot.workspace_languages


async def test_collect_context_cached(tmp_path: Path) -> None:
    s1 = await collect_context(tmp_path)
    s2 = await collect_context(tmp_path)
    assert s1 is s2  # cache TTL


async def test_collect_context_expires(tmp_path: Path) -> None:
    import time
    s1 = await collect_context(tmp_path)
    # Forcer expiration du cache
    ctx_mod._cache._value = (time.monotonic() - 31, s1)
    s2 = await collect_context(tmp_path)
    assert s1 is not s2  # nouveau snapshot
