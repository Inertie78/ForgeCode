# tests/benchmarks/agentic/test_scorer_quality.py

"""Tests de la dimension qualité dans le scorer."""

from __future__ import annotations

from forgecode.benchmarks.agentic.scorer import (
    QUALITY_REGRESSION_THRESHOLD,
    WEIGHT_EXTERNAL_TESTS,
    WEIGHT_EXTERNAL_TESTS_Q,
    WEIGHT_QUALITY,
    WEIGHT_SANDBOX,
    WEIGHT_SANDBOX_Q,
    QualityMetrics,
    WorkflowStep,
    score_workflow,
)
from forgecode.benchmarks.agentic.sandbox import SandboxResult


# ============================================================================
# HELPERS
# ============================================================================


def _sandbox(passed: bool, external: bool | None = None) -> SandboxResult:
    return SandboxResult(
        passed=passed,
        stdout="",
        stderr="",
        duration_s=0.1,
        exit_code=0 if passed else 1,
        external_passed=external,
    )

def _step(name: str, code: str, sandbox: SandboxResult) -> WorkflowStep:
    return WorkflowStep(step_name=name, code=code, sandbox=sandbox)


# ============================================================================
# QUALITY METRICS — PROPRIÉTÉS
# ============================================================================


class TestQualityMetricsProperties:
    def test_pylint_delta_computed(self):
        m = QualityMetrics(pylint_before=6.0, pylint_after=9.5)
        assert m.pylint_delta == 3.5

    def test_pylint_delta_none_if_missing(self):
        assert QualityMetrics(pylint_before=6.0).pylint_delta is None
        assert QualityMetrics(pylint_after=6.0).pylint_delta is None

    def test_improved_true(self):
        m = QualityMetrics(pylint_before=6.0, pylint_after=9.0)
        assert m.improved is True

    def test_improved_false_small_delta(self):
        m = QualityMetrics(pylint_before=8.0, pylint_after=8.2)
        assert m.improved is False

    def test_regressed_true(self):
        m = QualityMetrics(pylint_before=9.0, pylint_after=6.0)
        assert m.regressed is True

    def test_regressed_false_small_delta(self):
        m = QualityMetrics(pylint_before=8.0, pylint_after=7.8)
        assert m.regressed is False

    def test_complexity_introduced_true(self):
        m = QualityMetrics(xenon_rank_before="A", xenon_rank_after="C")
        assert m.complexity_introduced is True

    def test_complexity_introduced_false(self):
        m = QualityMetrics(xenon_rank_before="C", xenon_rank_after="B")
        assert m.complexity_introduced is False

    def test_complexity_introduced_false_if_missing(self):
        assert QualityMetrics(xenon_rank_after="C").complexity_introduced is False


# ============================================================================
# QUALITY METRICS — SCORE
# ============================================================================


class TestQualityMetricsScore:
    def test_full_score_pylint_10_xenon_a(self):
        m = QualityMetrics(pylint_after=10.0, xenon_rank_after="A")
        assert m.score == 1.0

    def test_full_score_pylint_10_xenon_b(self):
        m = QualityMetrics(pylint_after=10.0, xenon_rank_after="B")
        assert m.score == 1.0

    def test_half_score_pylint_ok_xenon_ko(self):
        m = QualityMetrics(pylint_after=10.0, xenon_rank_after="C")
        assert m.score == 0.5

    def test_half_score_pylint_ko_xenon_ok(self):
        m = QualityMetrics(pylint_after=8.5, xenon_rank_after="B")
        assert m.score == 0.5

    def test_zero_score_both_ko(self):
        m = QualityMetrics(pylint_after=8.5, xenon_rank_after="C")
        assert m.score == 0.0

    def test_zero_score_if_missing_data(self):
        assert QualityMetrics().score == 0.0
        assert QualityMetrics(pylint_after=10.0).score == 0.0


# ============================================================================
# SERIALISATION
# ============================================================================


class TestSerialization:
    def test_to_dict(self):
        m = QualityMetrics(
            pylint_before=6.0, pylint_after=10.0,
            xenon_rank_before="C", xenon_rank_after="A",
        )
        d = m.to_dict()
        assert d["pylint_before"] == 6.0
        assert d["pylint_after"] == 10.0
        assert d["improved"] is True
        assert d["regressed"] is False
        assert d["score"] == 1.0

    def test_from_dict_valid(self):
        data = {
            "pylint_before": 6.0,
            "pylint_after": 10.0,
            "xenon_rank_before": "C",
            "xenon_rank_after": "A",
        }
        m = QualityMetrics.from_dict(data)
        assert m is not None
        assert m.pylint_after == 10.0

    def test_from_dict_none(self):
        assert QualityMetrics.from_dict(None) is None
        assert QualityMetrics.from_dict({}) is None
        # Test volontairement non-conforme : un str ne devrait
        # jamais arriver, mais from_dict le gère gracieusement.
        assert QualityMetrics.from_dict("not a dict") is None  # type: ignore[arg-type]

# ============================================================================
# SCORE WORKFLOW — SANS QUALITY (RÉTROCOMPAT)
# ============================================================================


class TestScoreWorkflowWithoutQuality:
    def test_score_identical_to_before(self):
        """Tâche sans expected.quality → poids historiques."""
        code = 'def foo(x: int) -> int:\n    """Add one."""\n    return x + 1\n'
        step = _step("coder", code, _sandbox(True, external=True))
        task = {
            "expected": {
                "function_name": "foo",
                "external_tests": "external_tests/foo.py",
                "min_tests": 3,
            },
        }
        score = score_workflow([step], task)
        # Poids historiques : 0.4*sandbox + 0.4*external + 0.1*tests
        #                    + 0.05*naming + 0.05*types
        # = 0.4*1 + 0.4*1 + 0.1*(0/3=0) + 0.05*1 + 0.05*1 = 0.90
        assert score.score_final == 0.9
        assert score.quality_metrics is None

    def test_no_quality_flags(self):
        step = _step("coder", "x = 1", _sandbox(True))
        score = score_workflow([step], {"expected": {}})
        assert score.quality_regression is False
        assert score.complexity_introduced is False
        assert score.quality_improved is False


# ============================================================================
# SCORE WORKFLOW — AVEC QUALITY
# ============================================================================


class TestScoreWorkflowWithQuality:
    def test_quality_activated(self):
        """Tâche avec expected.quality → poids redistribués."""
        code = 'def foo(x: int) -> int:\n    """Add one."""\n    return x + 1\n'
        step = _step("coder", code, _sandbox(True, external=True))
        task = {
            "expected": {
                "function_name": "foo",
                "external_tests": "external_tests/foo.py",
                "min_tests": 3,
                "quality": {
                    "pylint_min_score": 10.0,
                    "xenon_max_rank": "B",
                },
            },
            "_quality_metrics": {
                "pylint_before": 6.0,
                "pylint_after": 10.0,
                "xenon_rank_before": "C",
                "xenon_rank_after": "A",
            },
        }
        score = score_workflow([step], task)
        # Poids quality : 0.3*sandbox + 0.3*external + 0.25*quality
        #               + 0.05*tests + 0.05*naming + 0.05*types
        # = 0.3*1 + 0.3*1 + 0.25*1 + 0.05*0 + 0.05*1 + 0.05*1 = 0.95
        assert score.score_final == 0.95
        assert score.quality_metrics is not None
        assert score.quality_improved is True

    def test_quality_half_score(self):
        step = _step(
            "coder",
            'def foo(x: int) -> int:\n    """Doc."""\n    return x\n',
            _sandbox(True, external=True),
        )
        task = {
            "expected": {
                "function_name": "foo",
                "external_tests": "external_tests/foo.py",
                "min_tests": 1,
                "quality": {},
            },
            "_quality_metrics": {
                "pylint_after": 8.0,
                "xenon_rank_after": "B",
            },
        }
        score = score_workflow([step], task)
        # quality=0.5
        # 0.3*sandbox(1) + 0.3*external(1) + 0.25*quality(0.5)
        # + 0.05*tests(0) + 0.05*naming(1) + 0.05*types(1)
        # = 0.3 + 0.3 + 0.125 + 0 + 0.05 + 0.05 = 0.825
        assert score.score_final == 0.825

    def test_quality_regression_flag(self):
        step = _step("coder", "x = 1", _sandbox(True, external=True))
        task = {
            "expected": {
                "external_tests": "external_tests/foo.py",
                "quality": {},
            },
            "_quality_metrics": {
                "pylint_before": 9.0,
                "pylint_after": 7.0,
                "xenon_rank_before": "A",
                "xenon_rank_after": "C",
            },
        }
        score = score_workflow([step], task)
        assert score.quality_regression is True
        assert score.complexity_introduced is True
        assert score.quality_improved is False

    def test_quality_declared_but_no_metrics(self):
        """expected.quality présent mais pas de _quality_metrics → fallback."""
        code = 'def foo(x: int) -> int:\n    """Doc."""\n    return x\n'
        step = _step("coder", code, _sandbox(True, external=True))
        task = {
            "expected": {
                "function_name": "foo",
                "external_tests": "external_tests/foo.py",
                "min_tests": 3,
                "quality": {},
            },
            # pas de _quality_metrics
        }
        score = score_workflow([step], task)
        # Poids historiques utilisés
        assert score.quality_metrics is None
        # 0.4 + 0.4 + 0 + 0.05 + 0.05 = 0.9
        assert score.score_final == 0.9


# ============================================================================
# POIDS — SANITY
# ============================================================================


class TestWeightsSanity:
    def test_historical_weights_sum_to_one(self):
        from forgecode.benchmarks.agentic.scorer import (
            WEIGHT_NAMING,
            WEIGHT_TESTS_COUNT,
            WEIGHT_TYPES,
        )
        total = (
            WEIGHT_SANDBOX
            + WEIGHT_EXTERNAL_TESTS
            + WEIGHT_TESTS_COUNT
            + WEIGHT_NAMING
            + WEIGHT_TYPES
        )
        assert abs(total - 1.0) < 1e-9

    def test_quality_weights_sum_to_one(self):
        from forgecode.benchmarks.agentic.scorer import (
            WEIGHT_NAMING_Q,
            WEIGHT_TESTS_COUNT_Q,
            WEIGHT_TYPES_Q,
        )
        total = (
            WEIGHT_SANDBOX_Q
            + WEIGHT_EXTERNAL_TESTS_Q
            + WEIGHT_QUALITY
            + WEIGHT_TESTS_COUNT_Q
            + WEIGHT_NAMING_Q
            + WEIGHT_TYPES_Q
        )
        assert abs(total - 1.0) < 1e-9

    def test_regression_threshold_value(self):
        assert QUALITY_REGRESSION_THRESHOLD == 0.5
