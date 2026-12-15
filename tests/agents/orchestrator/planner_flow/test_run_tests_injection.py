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
    return {
        "type": "edit",
        "tool": "write_file",
        "path": path,
        "files": [path],
    }


def _edit_file_step(path: str = "mod.py") -> dict[str, Any]:
    return {
        "type": "edit",
        "tool": "edit_file",
        "path": path,
        "files": [path],
    }


def _test_file_step(path: str = "test_cli.py") -> dict[str, Any]:
    """Écrit un fichier de test (déclenche l'injection)."""
    return {
        "type": "edit",
        "tool": "write_file",
        "path": path,
        "files": [path],
    }


def _read_file_step(path: str = "cli.py") -> dict[str, Any]:
    return {"type": "read", "tool": "read_file", "path": path, "files": [path]}


def _review_step() -> dict[str, Any]:
    return {"type": "review"}


def _finish_step() -> dict[str, Any]:
    return {"type": "finish"}


# ---------------------------------------------------------------------------
# Cas de base
# ---------------------------------------------------------------------------

class TestInjectionBasic:
    def test_write_file_on_test_file_injects_run_tests(self) -> None:
        plan = _plan(_test_file_step(), _finish_step())
        result = inject_run_tests(plan)
        assert len(result["steps"]) == 3
        assert result["steps"][1]["type"] == "test"
        assert result["steps"][1]["tool"] == "run_tests"

    def test_write_file_on_non_test_file_does_not_inject(self) -> None:
        """Bug B : write_file(cli.py) sans fichier de test → pas d'injection."""
        plan = _plan(_write_file_step("cli.py"), _finish_step())
        result = inject_run_tests(plan)
        assert not plan_has_run_tests_step(result)
        assert len(result["steps"]) == 2

    def test_edit_file_on_test_file_injects_run_tests(self) -> None:
        plan = _plan(_edit_file_step("test_mod.py"), _finish_step())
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
# Détection des fichiers de test
# ---------------------------------------------------------------------------

class TestTestFileDetection:
    def test_test_prefix(self) -> None:
        """``test_calculator.py`` → fichier de test."""
        plan = _plan(_test_file_step("test_calculator.py"))
        assert plan_has_run_tests_step(inject_run_tests(plan))

    def test_test_suffix(self) -> None:
        """``calculator_test.py`` → fichier de test."""
        plan = _plan(_test_file_step("calculator_test.py"))
        assert plan_has_run_tests_step(inject_run_tests(plan))

    def test_tests_directory(self) -> None:
        """``tests/test_calc.py`` → fichier de test (dossier tests/)."""
        plan = _plan(_test_file_step("tests/test_calc.py"))
        assert plan_has_run_tests_step(inject_run_tests(plan))

    def test_tests_directory_windows(self) -> None:
        """``tests\\test_calc.py`` (Windows) → fichier de test."""
        plan = _plan(_test_file_step("tests\\test_calc.py"))
        assert plan_has_run_tests_step(inject_run_tests(plan))

    def test_non_test_file(self) -> None:
        """``calculator.py`` → pas un fichier de test → pas d'injection."""
        plan = _plan(_write_file_step("calculator.py"))
        assert not plan_has_run_tests_step(inject_run_tests(plan))

    def test_any_test_file_in_plan_triggers(self) -> None:
        """Un seul fichier de test suffit à déclencher l'injection."""
        plan = _plan(
            _write_file_step("calculator.py"),
            _test_file_step("test_calculator.py"),
        )
        assert plan_has_run_tests_step(inject_run_tests(plan))


# ---------------------------------------------------------------------------
# Position dans le plan
# ---------------------------------------------------------------------------

class TestPosition:
    def test_run_tests_after_last_edit(self) -> None:
        plan = _plan(
            _test_file_step("test_a.py"),
            _test_file_step("test_b.py"),
            _finish_step(),
        )
        result = inject_run_tests(plan)
        tools = [s.get("tool") for s in result["steps"]]
        assert tools.index("run_tests") > tools.index("write_file")

    def test_run_tests_before_review(self) -> None:
        plan = _plan(
            _test_file_step("test_a.py"),
            _review_step(),
            _finish_step(),
        )
        result = inject_run_tests(plan)
        types = [s.get("type") for s in result["steps"]]
        assert types.index("test") < types.index("review")

    def test_run_tests_at_end_without_review(self) -> None:
        plan = _plan(_test_file_step("test_a.py"))
        result = inject_run_tests(plan)
        assert result["steps"][-1]["type"] == "test"
        assert result["steps"][-1]["tool"] == "run_tests"


# ---------------------------------------------------------------------------
# Idempotence
# ---------------------------------------------------------------------------

class TestIdempotence:
    def test_no_double_injection(self) -> None:
        plan = _plan(_test_file_step("test_a.py"))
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
            _test_file_step("test_a.py"),
            {"type": "test", "tool": "run_tests"},
        )
        result = inject_run_tests(plan)
        assert len(result["steps"]) == 2


# ---------------------------------------------------------------------------
# Immutabilité
# ---------------------------------------------------------------------------

class TestImmutability:
    def test_original_plan_not_mutated(self) -> None:
        plan = _plan(_test_file_step("test_a.py"))
        original_steps = list(plan["steps"])
        inject_run_tests(plan)
        assert plan["steps"] == original_steps

    def test_returns_new_dict(self) -> None:
        plan = _plan(_test_file_step("test_a.py"))
        result = inject_run_tests(plan)
        assert result is not plan


# ---------------------------------------------------------------------------
# Désactivation par env var
# ---------------------------------------------------------------------------

class TestEnvVarDisable:
    def test_disabled_via_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("FORGECODE_DISABLE_AUTO_RUN_TESTS", "1")
        plan = _plan(_test_file_step("test_a.py"))
        result = inject_run_tests(plan)
        assert not plan_has_run_tests_step(result)

    def test_env_var_other_value_does_not_disable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("FORGECODE_DISABLE_AUTO_RUN_TESTS", "0")
        plan = _plan(_test_file_step("test_a.py"))
        result = inject_run_tests(plan)
        assert plan_has_run_tests_step(result)


# ---------------------------------------------------------------------------
# Robustesse
# ---------------------------------------------------------------------------

class TestRobustness:
    def test_empty_plan(self) -> None:
        assert not inject_run_tests({})

    def test_steps_not_list(self) -> None:
        plan = {"steps": "not a list"}
        assert inject_run_tests(plan) == plan

    def test_step_not_dict_ignored(self) -> None:
        plan = {
            "steps": [
                "not a dict",
                _test_file_step("test_a.py"),
            ]
        }
        result = inject_run_tests(plan)
        assert plan_has_run_tests_step(result)

    def test_edit_without_path_still_triggers_if_test_file(self) -> None:
        # Un write_file sans path mais avec files=["test_a.py"] déclenche
        plan = {
            "steps": [
                {"type": "edit", "tool": "write_file", "files": ["test_a.py"]},
            ]
        }
        result = inject_run_tests(plan)
        assert plan_has_run_tests_step(result)

    def test_edit_without_files_no_injection(self) -> None:
        """Un edit sans fichiers listés ne déclenche pas l'injection."""
        plan = {"steps": [{"type": "edit", "tool": "write_file"}]}
        result = inject_run_tests(plan)
        assert not plan_has_run_tests_step(result)
