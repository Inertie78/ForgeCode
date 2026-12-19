# tests/core/planning/test_repo_map_helper.py

"""Tests de build_repo_map_text (helper extrait du planner)."""

from __future__ import annotations

from pathlib import Path

from forgecode.core.indexer import build_project_summary_with_analyses
from forgecode.core.planning.repo_map_helper import build_repo_map_text


def _mini_project(tmp_path: Path) -> Path:
    (tmp_path / "a.py").write_text(
        "def foo():\n    return 1\n", encoding="utf-8"
    )
    (tmp_path / "b.py").write_text(
        "from a import foo\n\n"
        "def bar():\n    return foo()\n",
        encoding="utf-8",
    )
    return tmp_path


def test_build_repo_map_text_returns_text(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    summary, analyses = build_project_summary_with_analyses(str(root))
    text = build_repo_map_text(analyses, summary)
    assert "Repo Map" in text


def test_build_repo_map_text_fail_safe(
    tmp_path: Path, monkeypatch
) -> None:
    """Si la Repo Map crashe, retourne '' (pas d'exception)."""
    root = _mini_project(tmp_path)
    summary, analyses = build_project_summary_with_analyses(str(root))

    import forgecode.core.repo_map as rm

    def _boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(rm, "select_symbols", _boom)
    text = build_repo_map_text(analyses, summary)
    assert text == ""


def test_build_repo_map_text_respects_budget(
    tmp_path: Path, monkeypatch
) -> None:
    """Le budget passé est bien transmis à select_symbols."""
    root = _mini_project(tmp_path)
    summary, analyses = build_project_summary_with_analyses(str(root))

    import forgecode.core.repo_map as rm

    captured: dict = {}
    original = rm.select_symbols

    def _spy(*args, **kwargs):
        captured["budget"] = kwargs.get("budget_tokens")
        return original(*args, **kwargs)

    monkeypatch.setattr(rm, "select_symbols", _spy)
    build_repo_map_text(analyses, summary, budget_tokens=50)
    assert captured.get("budget") == 50
