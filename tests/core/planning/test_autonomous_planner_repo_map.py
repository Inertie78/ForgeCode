# tests/core/planning/test_autonomous_planner_repo_map.py

"""Tests de l'intégration Repo Map dans AutonomousPlanner."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.core.planning.autonomous_planner import AutonomousPlanner
from tests.core.planning._fake_llm import PlanningFakeLLM


def _plan_json() -> str:
    """Réponse JSON minimale valide pour le planner."""
    return json.dumps(
        {
            "objective": "test",
            "rationale": "test",
            "is_complete": True,
            "steps": [
                {
                    "id": 0,
                    "description": "noop",
                    "files": [],
                    "symbols": [],
                    "depends_on": [],
                    "success_criteria": "n/a",
                }
            ],
        }
    )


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


def _make_planner(
    *, repo_map_enabled: bool = True, repo_map_budget: int = 2000
) -> tuple[AutonomousPlanner, PlanningFakeLLM]:
    """Construit un planner + fake LLM configuré."""
    fake = PlanningFakeLLM(_plan_json())
    planner = AutonomousPlanner(
        fake,
        repo_map_enabled=repo_map_enabled,
        repo_map_budget=repo_map_budget,
    )
    return planner, fake


@pytest.mark.asyncio
async def test_plan_includes_repo_map_by_default(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    planner, fake = _make_planner()
    await planner.plan("test", root)
    assert len(fake.prompts) == 1
    assert "Repo Map" in fake.prompts[0]


@pytest.mark.asyncio
async def test_plan_skips_repo_map_when_disabled(tmp_path: Path) -> None:
    root = _mini_project(tmp_path)
    planner, fake = _make_planner(repo_map_enabled=False)
    await planner.plan("test", root)
    assert len(fake.prompts) == 1
    assert "Repo Map" not in fake.prompts[0]


@pytest.mark.asyncio
async def test_plan_repo_map_fail_safe(
    tmp_path: Path, monkeypatch
) -> None:
    """Si la Repo Map crashe, le plan continue sans (fail-safe)."""
    root = _mini_project(tmp_path)
    planner, fake = _make_planner()

    import forgecode.core.repo_map as repo_map_mod

    def _boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(repo_map_mod, "select_symbols", _boom)
    await planner.plan("test", root)
    assert len(fake.prompts) == 1
    assert "Repo Map" not in fake.prompts[0]


@pytest.mark.asyncio
async def test_plan_repo_map_respects_budget(
    tmp_path: Path, monkeypatch
) -> None:
    """Le budget passé est bien transmis à select_symbols."""
    root = _mini_project(tmp_path)
    planner, _fake = _make_planner(repo_map_budget=50)

    import forgecode.core.repo_map as repo_map_mod

    captured: dict = {}
    original = repo_map_mod.select_symbols

    def _spy(*args, **kwargs):
        captured["budget"] = kwargs.get("budget_tokens")
        return original(*args, **kwargs)

    monkeypatch.setattr(repo_map_mod, "select_symbols", _spy)
    await planner.plan("test", root)
    assert captured.get("budget") == 50


@pytest.mark.asyncio
async def test_plan_uses_single_pass(
    tmp_path: Path, monkeypatch
) -> None:
    """build_project_summary_with_analyses est appelé une seule fois."""
    root = _mini_project(tmp_path)
    planner, fake = _make_planner()

    import forgecode.core.planning.autonomous_planner as mod

    calls = {"count": 0}
    original = mod.build_project_summary_with_analyses

    def _spy(*args, **kwargs):
        calls["count"] += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(mod, "build_project_summary_with_analyses", _spy)
    await planner.plan("test", root)
    assert calls["count"] == 1
    assert len(fake.prompts) == 1
