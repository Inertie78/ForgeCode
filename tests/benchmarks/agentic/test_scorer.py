# tests/benchmarks/agentic/test_scorer.py

"""Tests de benchmarks.agentic.scorer."""

from __future__ import annotations

from benchmarks.agentic.scorer import (
    STEP_CODER,
    STEP_DEBUGGER,
    WorkflowScore,
    WorkflowStep,
    score_workflow,
)
from benchmarks.agentic.sandbox import SandboxResult


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _sandbox(passed: bool, duration_s: float = 0.1, **kwargs) -> SandboxResult:
    return SandboxResult(
        passed=passed,
        exit_code=0 if passed else 1,
        stdout="",
        stderr="",
        duration_s=duration_s,
        timed_out=kwargs.get("timed_out", False),
        error=kwargs.get("error"),
        markdown_stripped=kwargs.get("markdown_stripped", False),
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

FIB_TASK = {
    "id": "fibonacci",
    "expected": {
        "function_name": "fibonacci",
        "test_file": "tests/test_fibonacci.py",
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
# score_workflow — cas nominaux
# ---------------------------------------------------------------------------


class TestScoreWorkflowNominal:
    def test_perfect_run(self):
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK)
        assert score.success_final is True
        assert score.score_final == 1.0
        assert score.turns == 1
        assert score.errors_found_total == 0
        assert score.false_positives == 0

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
# score_final — multi-critères
# ---------------------------------------------------------------------------


class TestScoreFinalCriteria:
    def test_sandbox_fail_zeroes_main_weight(self):
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(False))]
        score = score_workflow(steps, FIB_TASK)
        # sandbox=0 → perte de 0.6, mais naming/types/tests restent
        assert score.score_final < 0.5

    def test_missing_function_name(self):
        code = 'def fib(n: int) -> int:\n    """Doc."""\n    return n'
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK)
        assert score.score_final == 0.9

    def test_insufficient_tests(self):
        # FIB_TASK attend min_tests=3, on en fournit 1
        task = {**FIB_TASK, "_generated_tests": "def test_0(): pass"}
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        # tests=1/3 ≈ 0.333 → 0.6 + 0.2*0.333 + 0.1 + 0.1 = 0.867
        assert 0.8 <= score.score_final < 0.9

    def test_no_types_no_docstring(self):
        code = "def fibonacci(n): return n"
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK)
        # types=0 → -0.1
        assert score.score_final == 0.9

    def test_no_expected_spec(self):
        task = {"id": "x"}
        steps = [WorkflowStep(STEP_CODER, code="def f(): pass", sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        # pas de spec → naming=tests=1.0, types=0
        assert score.score_final == 0.9

    def test_class_name_matches(self):
        task = {
            "id": "refactor",
            "expected": {"class_name": "Circle", "min_tests": 1},
            "_generated_tests": "def test_1(): pass",
        }
        code = 'class Circle:\n    def area(self): return 0'
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        # naming OK → 0.6 + 0.2 + 0.1 + types(0) = 0.9
        assert score.score_final == 0.9

    def test_class_name_missing(self):
        task = {
            "id": "refactor",
            "expected": {"class_name": "Circle", "min_tests": 1},
            "_generated_tests": "def test_1(): pass",
        }
        code = "def area(r): return 0"
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        # naming KO → 0.6 + 0.2 + 0.0 + 0.0 = 0.8
        assert score.score_final == 0.8

    def test_both_function_and_class_accepts_either(self):
        task = {
            "id": "x",
            "expected": {
                "function_name": "foo",
                "class_name": "Bar",
                "min_tests": 1,
            },
            "_generated_tests": "def test_1(): pass",
        }
        # Seule la classe matche → naming = 1.0
        code = "class Bar: pass"
        steps = [WorkflowStep(STEP_CODER, code=code, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.score_final >= 0.9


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
        # Seul le dernier échec (debugger) est corrigé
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
        steps = [
            WorkflowStep(STEP_DEBUGGER, code="y", sandbox=_sandbox(True)),
        ]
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
            "details",
        }

    def test_score_rounded(self):
        steps = [WorkflowStep(STEP_CODER, code=FIB_CODE, sandbox=_sandbox(True))]
        score = score_workflow(steps, FIB_TASK)
        d = score.to_dict()
        assert isinstance(d["score_final"], float)
        assert d["score_final"] == 1.0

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
        """Reviewer dit 'ok' alors que la sandbox échoue."""
        task = {**FIB_TASK, "_reviewer_verdict": "ok"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(False))]
        score = score_workflow(steps, task)
        assert score.reviewer_verdict == "ok"
        assert score.reviewer_false_positive is True

    def test_reviewer_no_false_positive_on_success(self):
        """Reviewer dit 'ok' et sandbox passe → pas de faux positif."""
        task = {**FIB_TASK, "_reviewer_verdict": "ok"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.reviewer_false_positive is False

    def test_reviewer_ko_on_failure_not_false_positive(self):
        """Reviewer dit 'ko' sur un échec → pas de faux positif."""
        task = {**FIB_TASK, "_reviewer_verdict": "ko"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(False))]
        score = score_workflow(steps, task)
        assert score.reviewer_false_positive is False

    def test_reviewer_false_negative_detected(self):
        """Reviewer dit 'ko' alors que la sandbox passe."""
        task = {**FIB_TASK, "_reviewer_verdict": "ko"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(True))]
        score = score_workflow(steps, task)
        assert score.reviewer_verdict == "ko"
        assert score.reviewer_false_negative is True

    def test_reviewer_no_false_negative_on_failure(self):
        """Reviewer dit 'ko' sur un échec → pas de faux négatif."""
        task = {**FIB_TASK, "_reviewer_verdict": "ko"}
        steps = [WorkflowStep(STEP_CODER, sandbox=_sandbox(False))]
        score = score_workflow(steps, task)
        assert score.reviewer_false_negative is False
