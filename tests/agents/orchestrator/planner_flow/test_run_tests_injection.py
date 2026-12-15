# tests/agents/orchestrator/planner_flow/test_run_tests_injection.py

"""Tests unitaires pour run_tests_injection.inject_run_tests."""

from __future__ import annotations

from typing import Any

import pytest

from forgecode.agents.orchestrator.planner_flow.run_tests_injection import (
    inject_run_tests,
    plan_has_run_tests_step,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _plan(*steps: dict[str, Any]) -> dict[str, Any]:
    return {"objective": "test", "steps": list(steps)}


def _write_file_step(path: str = "cli.py") -> dict[str, Any]:
    return {"type": "edit", "tool": "write_file", "path": path}


def _edit_file_step(path: str = "mod.py") -> dict[str, Any]:
    return {"type": "edit", "tool": "edit_file", "path": path}


def _read_file_step(path: str = "cli.py") -> dict[str, Any]:
    return {"type": "read", "tool": "read_file", "path": path}


def _review_step() -> dict[str, Any]:
    return {"type": "review"}


def _finish_step() -> dict[str, Any]:
    return {"type": "finish"}


# ---------------------------------------------------------------------------
# Cas de base
# ---------------------------------------------------------------------------

class TestInjectionBasic:
    def test_write_file_injects_run_tests(self) -> None:
        plan = _plan(_write_file_step(), _finish_step())
        result = inject_run_tests(plan)
        assert len(result["steps"]) == 3
        assert result["steps"][1]["type"] == "test"
        assert result["steps"][1]["tool"] == "run_tests"

    def test_edit_file_injects_run_tests(self) -> None:
        plan = _plan(_edit_file_step(), _finish_step())
        result = inject_run_tests(plan)
        assert plan_has_run_tests_step(result)

    def test_no_edit_step_no_injection(self) -> None:
        plan = _plan(_read_file_step(), _finish_step())
        result = inject_run_tests(plan)
        assert not plan_has_run_tests_step(result)
        assert len(result["steps"]) == 2

    def test_plan_unchanged_when_no_edit(self) -> None:
        plan = _plan(_read_file_step(), _finish_step())
        result = inject_run_tests(plan)
        assert result == plan


# ---------------------------------------------------------------------------
# Position dans le plan
# ---------------------------------------------------------------------------

class TestPosition:
    def test_run_tests_after_last_edit(self) -> None:
        plan = _plan(
            _read_file_step("a.py"),
            _write_file_step("a.py"),
            _read_file_step("b.py"),
            _write_file_step("b.py"),
            _finish_step(),
        )
        result = inject_run_tests(plan)
        tools = [s.get("tool") for s in result["steps"]]
        # run_tests doit être après le dernier write_file
        assert tools.index("run_tests") > tools.index("write_file")

    def test_run_tests_before_review(self) -> None:
        plan = _plan(_write_file_step(), _review_step(), _finish_step())
        result = inject_run_tests(plan)
        types = [s.get("type") for s in result["steps"]]
        assert types.index("test") < types.index("review")

    def test_run_tests_at_end_without_review(self) -> None:
        plan = _plan(_write_file_step())
        result = inject_run_tests(plan)
        assert result["steps"][-1]["type"] == "test"
        assert result["steps"][-1]["tool"] == "run_tests"


# ---------------------------------------------------------------------------
# Idempotence
# ---------------------------------------------------------------------------

class TestIdempotence:
    def test_no_double_injection(self) -> None:
        plan = _plan(_write_file_step())
        once = inject_run_tests(plan)
        twice = inject_run_tests(once)
        count = sum(
            1
            for s in twice["steps"]
            if s.get("type") == "test" and s.get("tool") == "run_tests"
        )
        assert count == 1

    def test_plan_already_has_run_tests(self) -> None:
        plan = _plan(
            _write_file_step(),
            {"type": "test", "tool": "run_tests"},
        )
        result = inject_run_tests(plan)
        # Pas de nouvelle injection
        assert len(result["steps"]) == 2


# ---------------------------------------------------------------------------
# Immutabilité
# ---------------------------------------------------------------------------

class TestImmutability:
    def test_original_plan_not_mutated(self) -> None:
        plan = _plan(_write_file_step())
        original_steps = list(plan["steps"])
        inject_run_tests(plan)
        assert plan["steps"] == original_steps

    def test_returns_new_dict(self) -> None:
        plan = _plan(_write_file_step())
        result = inject_run_tests(plan)
        assert result is not plan


# ---------------------------------------------------------------------------
# Désactivation par env var
# ---------------------------------------------------------------------------

class TestEnvVarDisable:
    def test_disabled_via_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("FORGECODE_DISABLE_AUTO_RUN_TESTS", "1")
        plan = _plan(_write_file_step())
        result = inject_run_tests(plan)
        assert not plan_has_run_tests_step(result)

    def test_env_var_other_value_does_not_disable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("FORGECODE_DISABLE_AUTO_RUN_TESTS", "0")
        plan = _plan(_write_file_step())
        result = inject_run_tests(plan)
        assert plan_has_run_tests_step(result)


# ---------------------------------------------------------------------------
# Robustesse
# ---------------------------------------------------------------------------

class TestRobustness:
    def test_empty_plan(self) -> None:
        assert inject_run_tests({}) == {}

    def test_steps_not_list(self) -> None:
        plan = {"steps": "not a list"}
        assert inject_run_tests(plan) == plan

    def test_step_not_dict_ignored(self) -> None:
        plan = {
            "steps": [
                "not a dict",
                _write_file_step(),
            ]
        }
        result = inject_run_tests(plan)
        assert plan_has_run_tests_step(result)

    def test_edit_without_path_still_triggers(self) -> None:
        # Un write_file sans path reste un edit (pour l'injection)
        plan = {"steps": [{"type": "edit", "tool": "write_file"}]}
        result = inject_run_tests(plan)
        assert plan_has_run_tests_step(result)
