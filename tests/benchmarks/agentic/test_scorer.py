# tests/benchmarks/agentic/test_scorer.py

"""Tests de benchmarks.agentic.scorer."""

from __future__ import annotations

import pytest
from forgecode.benchmarks.agentic.scorer import _score_external_tests

from forgecode.benchmarks.agentic.scorer import (
    FALLBACK_NO_EXTERNAL_TESTS_MAX,
    STEP_CODER,
    STEP_DEBUGGER,
    WEIGHT_EXTERNAL_TESTS,
    WEIGHT_NAMING,
    WEIGHT_SANDBOX,
    WEIGHT_TESTS_COUNT,
    WEIGHT_TYPES,
    WorkflowStep,
    score_workflow,
)
from forgecode.benchmarks.agentic.sandbox import SandboxResult


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _sandbox(
    passed: bool,
    duration_s: float = 0.1,
    external_passed: bool | None = None,
    **kwargs,
) -> SandboxResult:
    """Construit un SandboxResult factice pour les tests."""
    return SandboxResult(
        passed=passed,
        exit_code=0 if passed else 1,
        stdout="",
        stderr="",
        duration_s=duration_s,
        timed_out=kwargs.get("timed_out", False),
        error=kwargs.get("error"),
        markdown_stripped=kwargs.get("markdown_stripped", False),
        external_passed=external_passed,
    )


FIB_CODE = (
    'def fibonacci(n: int) -> int:\n'
    '    """Retourne le n-ième nombre de Fibonacci."""\n'
    "    if n < 2:\n"
    "        return n\n"
    "    return fibonacci(n - 1) + fibonacci(n - 2)\n"
)

FIB_TESTS = (
    "from solution import fibonacci\n"
    "def test_0(): assert fibonacci(0) == 0\n"
    "def test_1(): assert fibonacci(1) == 1\n"
    "def test_10(): assert fibonacci(10) == 55\n"
)

# Tâche AVEC external_tests → pas de fallback, score plein possible
FIB_TASK = {
    "id": "fibonacci",
    "expected": {
        "function_name": "fibonacci",
        "external_tests": "external_tests/fibonacci.py",
        "min_tests": 3,
    },
    "_generated_tests": FIB_TESTS,
}

# Tâche SANS external_tests → fallback pénalisant (plafond 0.3)
FIB_TASK_NO_EXTERNAL = {
    "id": "fibonacci",
    "expected": {
        "function_name": "fibonacci",
        "min_tests": 3,
    },
    "_generated_tests": FIB_TESTS,
}


# ---------------------------------------------------------------------------
# WorkflowStep
# ---------------------------------------------------------------------------


class TestWorkflowStep:
    def test_to_dict_minimal(self):
        step = WorkflowStep(step_name="coder")
        d = step.to_dict()
        assert d["step_name"] == "coder"
        assert d["code"] == ""
        assert d["sandbox"] is None

    def test_to_dict_with_sandbox(self):
        step = WorkflowStep(step_name="coder", code="x=1", sandbox=_sandbox(True))
        d = step.to_dict()
        assert d["sandbox"]["passed"] is True


# ---------------------------------------------------------------------------
# Poids — invariants
# ---------------------------------------------------------------------------


class TestWeights:
    def test_weights_sum_to_one(self):
        total = (
            WEIGHT_SANDBOX
            + WEIGHT_EXTERNAL_TESTS
            + WEIGHT_TESTS_COUNT
            + WEIGHT_NAMING
            + WEIGHT_TYPES
        )
        assert abs(total - 1.0) < 1e-9


# ---------------------------------------------------------------------------
# score_workflow — cas nominaux
# ---------------------------------------------------------------------------


class TestScoreWorkflowNominal:
    def test_perfect_run_with_external(self):
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=sandbox)]
        score = score_workflow(steps, FIB_TASK)
        assert score.success_final is True
        # 0.4 + 0.4 + 0.1 + 0.05 + 0.05 = 1.0
        assert score.score_final == 1.0
        assert score.turns == 1
        assert score.errors_found_total == 0
        assert score.false_positives == 0

    def test_perfect_run_without_external_capped(self):
        """Sans external_tests, le fallback plafonne le score à 0.3."""
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK_NO_EXTERNAL)
        assert score.success_final is True
        assert score.score_final == FALLBACK_NO_EXTERNAL_TESTS_MAX

    def test_external_failed_penalizes(self):
        """Avec external_tests configuré mais échoué, on perd 0.4."""
        sandbox = _sandbox(True, external_passed=False)
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=sandbox)]
        score = score_workflow(steps, FIB_TASK)
        # 0.4 + 0.0 + 0.1 + 0.05 + 0.05 = 0.6
        assert score.score_final == 0.6

    def test_no_steps(self):
        score = score_workflow([], FIB_TASK)
        assert score.success_final is False
        assert score.score_final == 0.0
        assert score.turns == 0

    def test_final_step_without_sandbox(self):
        steps = [WorkflowStep("planner", code="plan")]
        score = score_workflow(steps, FIB_TASK)
        assert score.success_final is False
        assert score.score_final == 0.0
        assert score.turns == 1


# ---------------------------------------------------------------------------
# score_final — multi-critères (avec external_tests)
# ---------------------------------------------------------------------------


class TestScoreFinalCriteria:
    """Toutes ces tâches ont external_tests → pas de fallback."""

    def test_sandbox_fail_zeroes_main_weight(self):
        sandbox = _sandbox(False, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=sandbox)]
        score = score_workflow(steps, FIB_TASK)
        # 0.0 + 0.4 + 0.1 + 0.05 + 0.05 = 0.6
        assert score.score_final == 0.6

    def test_missing_function_name(self):
        code = 'def fib(n: int) -> int:\n    """Doc."""\n    return n'
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=sandbox)]
        score = score_workflow(steps, FIB_TASK)
        # 0.4 + 0.4 + 0.1 + 0.0 + 0.05 = 0.95
        assert score.score_final == 0.95

    def test_insufficient_tests(self):
        # FIB_TASK attend min_tests=3, on en fournit 1
        task = {**FIB_TASK, "_generated_tests": "def test_0(): pass"}
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=sandbox)]
        score = score_workflow(steps, task)
        # 0.4 + 0.4 + 0.1*(1/3) + 0.05 + 0.05 = 0.933
        assert 0.9 <= score.score_final < 0.95

    def test_no_types_no_docstring(self):
        code = "def fibonacci(n): return n"
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=sandbox)]
        score = score_workflow(steps, FIB_TASK)
        # 0.4 + 0.4 + 0.1 + 0.05 + 0.0 = 0.95
        assert score.score_final == 0.95

    def test_no_expected_spec_with_external(self):
        task = {
            "id": "x",
            "expected": {"external_tests": "external_tests/x.py"},
        }
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code="def f(): pass", sandbox=sandbox)]
        score = score_workflow(steps, task)
        # pas de spec → naming=tests=1.0, types=0
        # 0.4 + 0.4 + 0.1 + 0.05 + 0.0 = 0.95
        assert score.score_final == 0.95

    def test_class_name_matches(self):
        task = {
            "id": "refactor",
            "expected": {
                "class_name": "Circle",
                "external_tests": "external_tests/refactor.py",
                "min_tests": 1,
            },
            "_generated_tests": "def test_1(): pass",
        }
        code = "class Circle:\n    def area(self): return 0"
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=sandbox)]
        score = score_workflow(steps, task)
        # 0.4 + 0.4 + 0.1 + 0.05 + types(0) = 0.95
        assert score.score_final == 0.95

    def test_class_name_missing(self):
        task = {
            "id": "refactor",
            "expected": {
                "class_name": "Circle",
                "external_tests": "external_tests/refactor.py",
                "min_tests": 1,
            },
            "_generated_tests": "def test_1(): pass",
        }
        code = "def area(r): return 0"
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=sandbox)]
        score = score_workflow(steps, task)
        # 0.4 + 0.4 + 0.1 + 0.0 + 0.0 = 0.9
        assert score.score_final == 0.9

    def test_both_function_and_class_accepts_either(self):
        task = {
            "id": "x",
            "expected": {
                "function_name": "foo",
                "class_name": "Bar",
                "external_tests": "external_tests/x.py",
                "min_tests": 1,
            },
            "_generated_tests": "def test_1(): pass",
        }
        # Seule la classe matche → naming = 1.0
        code = "class Bar: pass"
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=sandbox)]
        score = score_workflow(steps, task)
        # 0.4 + 0.4 + 0.1 + 0.05 + 0.0 = 0.95
        assert score.score_final == 0.95


# ---------------------------------------------------------------------------
# Fallback pénalisant (sans external_tests)
# ---------------------------------------------------------------------------


class TestFallbackNoExternalTests:
    """Vérifie que le plafond 0.3 s'applique quand external_tests manque."""

    def test_capped_even_when_everything_passes(self):
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK_NO_EXTERNAL)
        assert score.score_final == FALLBACK_NO_EXTERNAL_TESTS_MAX

    def test_not_capped_when_external_present(self):
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=sandbox)]
        score = score_workflow(steps, FIB_TASK)
        assert score.score_final > FALLBACK_NO_EXTERNAL_TESTS_MAX

    def test_capped_when_task_has_no_expected(self):
        task = {"id": "x", "_generated_tests": FIB_TESTS}
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.score_final == FALLBACK_NO_EXTERNAL_TESTS_MAX


# ---------------------------------------------------------------------------
# errors_found / errors_fixed
# ---------------------------------------------------------------------------


class TestErrorsDiagnostic:
    def test_one_failure_then_success(self):
        steps = [
            WorkflowStep(STEP_CODER, code="x", sandbox=_sandbox(False)),
            WorkflowStep(STEP_DEBUGGER, code="y", sandbox=_sandbox(True)),
        ]
        score = score_workflow(steps, FIB_TASK)
        assert score.errors_found_by_step == {STEP_CODER: 1}
        assert score.errors_fixed_by_step == {STEP_CODER: 1}
        assert score.errors_found_total == 1
        assert score.errors_fixed_total == 1

    def test_two_failures_one_success(self):
        steps = [
            WorkflowStep(STEP_CODER, code="x", sandbox=_sandbox(False)),
            WorkflowStep(STEP_DEBUGGER, code="y", sandbox=_sandbox(False)),
            WorkflowStep(STEP_DEBUGGER, code="z", sandbox=_sandbox(True)),
        ]
        score = score_workflow(steps, FIB_TASK)
        assert score.errors_found_by_step == {STEP_CODER: 1, STEP_DEBUGGER: 1}
        assert score.errors_fixed_by_step == {STEP_DEBUGGER: 1}
        assert score.errors_found_total == 2
        assert score.errors_fixed_total == 1

    def test_never_fixed(self):
        steps = [
            WorkflowStep(STEP_CODER, code="x", sandbox=_sandbox(False)),
            WorkflowStep(STEP_DEBUGGER, code="y", sandbox=_sandbox(False)),
        ]
        score = score_workflow(steps, FIB_TASK)
        assert score.errors_found_total == 2
        assert score.errors_fixed_total == 0


# ---------------------------------------------------------------------------
# false_positives
# ---------------------------------------------------------------------------


class TestFalsePositives:
    def test_debugger_after_passed(self):
        steps = [
            WorkflowStep(STEP_CODER, code="x", sandbox=_sandbox(True)),
            WorkflowStep(STEP_DEBUGGER, code="y", sandbox=_sandbox(True)),
        ]
        score = score_workflow(steps, FIB_TASK)
        assert score.false_positives == 1

    def test_debugger_after_failed_not_false_positive(self):
        steps = [
            WorkflowStep(STEP_CODER, code="x", sandbox=_sandbox(False)),
            WorkflowStep(STEP_DEBUGGER, code="y", sandbox=_sandbox(True)),
        ]
        score = score_workflow(steps, FIB_TASK)
        assert score.false_positives == 0

    def test_debugger_without_prior_sandbox(self):
        steps = [WorkflowStep(STEP_DEBUGGER, code="y", sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK)
        assert score.false_positives == 0


# ---------------------------------------------------------------------------
# Coût
# ---------------------------------------------------------------------------


class TestCost:
    def test_turns_equals_step_count(self):
        steps = [
            WorkflowStep(STEP_CODER, sandbox=_sandbox(True)),
            WorkflowStep(STEP_DEBUGGER, sandbox=_sandbox(True)),
        ]
        score = score_workflow(steps, FIB_TASK)
        assert score.turns == 2

    def test_total_time_sums_sandbox_durations(self):
        steps = [
            WorkflowStep(STEP_CODER, sandbox=_sandbox(True, duration_s=0.5)),
            WorkflowStep(STEP_DEBUGGER, sandbox=_sandbox(True, duration_s=1.2)),
        ]
        score = score_workflow(steps, FIB_TASK)
        assert abs(score.total_time_s - 1.7) < 1e-6

    def test_total_tokens_from_task(self):
        task = {**FIB_TASK, "_total_tokens": 1234}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.total_tokens == 1234


# ---------------------------------------------------------------------------
# to_dict
# ---------------------------------------------------------------------------


class TestToDict:
    def test_shape(self):
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK)
        d = score.to_dict()
        assert set(d.keys()) == {
            "success_final",
            "score_final",
            "errors_found_by_step",
            "errors_fixed_by_step",
            "errors_found_total",
            "errors_fixed_total",
            "false_positives",
            "reviewer_verdict",
            "reviewer_agrees_with_sandbox",
            "reviewer_false_positive",
            "reviewer_false_negative",
            "turns",
            "total_time_s",
            "total_tokens",
            "total_power_wh",               # ← AJOUTÉ
            "power_details",                # ← AJOUTÉ
            "details",
            # Phase 5 : instrumentation agents
            "architect_used",
            "analysis_used",
            "debugger_used",
            "reviewer_used",
            # Phase 6 : qualité
            "quality_metrics",
            "quality_regression",
            "complexity_introduced",
            "quality_improved",
        }

    def test_score_rounded_with_external(self):
        sandbox = _sandbox(True, external_passed=True)
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=sandbox)]
        score = score_workflow(steps, FIB_TASK)
        d = score.to_dict()
        assert isinstance(d["score_final"], float)
        assert d["score_final"] == 1.0


# ---------------------------------------------------------------------------
# Reviewer
# ---------------------------------------------------------------------------


class TestReviewerFields:
    def test_reviewer_absent_by_default(self):
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK)
        assert score.reviewer_verdict is None
        assert score.reviewer_agrees_with_sandbox is None

    def test_reviewer_ok_on_success(self):
        task = {**FIB_TASK, "_reviewer_verdict": "ok"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.reviewer_verdict == "ok"
        assert score.reviewer_agrees_with_sandbox is True

    def test_reviewer_disagrees(self):
        task = {**FIB_TASK, "_reviewer_verdict": "ko"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.reviewer_verdict == "ko"
        assert score.reviewer_agrees_with_sandbox is False

    def test_reviewer_false_positive_detected(self):
        task = {**FIB_TASK, "_reviewer_verdict": "ok"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(False))]
        score = score_workflow(steps, task)
        assert score.reviewer_verdict == "ok"
        assert score.reviewer_false_positive is True

    def test_reviewer_no_false_positive_on_success(self):
        task = {**FIB_TASK, "_reviewer_verdict": "ok"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.reviewer_false_positive is False

    def test_reviewer_ko_on_failure_not_false_positive(self):
        task = {**FIB_TASK, "_reviewer_verdict": "ko"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(False))]
        score = score_workflow(steps, task)
        assert score.reviewer_false_positive is False

    def test_reviewer_false_negative_detected(self):
        task = {**FIB_TASK, "_reviewer_verdict": "ko"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.reviewer_verdict == "ko"
        assert score.reviewer_false_negative is True

    def test_reviewer_no_false_negative_on_failure(self):
        task = {**FIB_TASK, "_reviewer_verdict": "ko"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(False))]
        score = score_workflow(steps, task)
        assert score.reviewer_false_negative is False


# ============================================================================
# SCORE GRANULAIRE DES TESTS EXTERNES (#31-bis)
# ============================================================================


class TestScoreExternalTestsGranular:
    """Comportement granulaire de _score_external_tests."""

    def test_no_external_tests_returns_zero(self):
        """Pas de external_tests déclaré → 0.0 (pénalité)."""
        assert _score_external_tests(True, 1.0, {}) == 0.0
        assert _score_external_tests(False, 0.0, {}) == 0.0
        assert _score_external_tests(None, None, {"external_tests": ""}) == 0.0

    def test_granular_score_used_when_available(self):
        """external_score granulaire prime sur external_passed."""
        # 7 passed, 10 failed → 7/17 ≈ 0.4118
        score = _score_external_tests(
            external_passed=False,
            external_score=7 / 17,
            expected={"external_tests": "external_tests/foo.py"},
        )
        assert score == pytest.approx(7 / 17, abs=1e-4)

    def test_granular_perfect_score(self):
        """24/24 passed → 1.0."""
        score = _score_external_tests(
            external_passed=True,
            external_score=1.0,
            expected={"external_tests": "external_tests/foo.py"},
        )
        assert score == 1.0

    def test_granular_zero_score(self):
        """0/24 passed → 0.0."""
        score = _score_external_tests(
            external_passed=False,
            external_score=0.0,
            expected={"external_tests": "external_tests/foo.py"},
        )
        assert score == 0.0

    def test_fallback_binary_when_no_granular(self):
        """Sans external_score, fallback binaire historique."""
        expected = {"external_tests": "external_tests/foo.py"}
        assert _score_external_tests(True, None, expected) == 1.0
        assert _score_external_tests(False, None, expected) == 0.0
        assert _score_external_tests(None, None, expected) == 0.0

    def test_score_is_clamped_to_unit_interval(self):
        """Le score est clampé à [0, 1]."""
        expected = {"external_tests": "external_tests/foo.py"}
        assert _score_external_tests(True, 1.5, expected) == 1.0
        assert _score_external_tests(True, -0.5, expected) == 0.0
