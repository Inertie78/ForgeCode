# tests/benchmarks/agentic/test_harness_quality.py

"""Tests d'agrégation qualité dans CellSummaryAgentic.finalize()."""

from __future__ import annotations

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic
from forgecode.benchmarks.agentic.scorer import (
    QualityMetrics,
    WorkflowScore,
)
from forgecode.benchmarks.agentic.workflow_llm import WorkflowResult


# ============================================================================
# HELPERS
# ============================================================================


def _make_result(
    score: WorkflowScore,
    error: str | None = None,
    task_id: str = "test_task",
) -> WorkflowResult:
    """Construit un WorkflowResult réel pour les tests."""
    return WorkflowResult(
        task_id=task_id,
        score=score,
        steps=[],
        error=error,
    )

def _score_with_quality(
    pylint_before: float | None,
    pylint_after: float | None,
    xenon_before: str | None = None,
    xenon_after: str | None = None,
) -> WorkflowScore:
    metrics = QualityMetrics(
        pylint_before=pylint_before,
        pylint_after=pylint_after,
        xenon_rank_before=xenon_before,
        xenon_rank_after=xenon_after,
    )
    return WorkflowScore(
        success_final=True,
        score_final=0.9,
        quality_metrics=metrics,
        quality_regression=metrics.regressed,
        complexity_introduced=metrics.complexity_introduced,
        quality_improved=metrics.improved,
    )


def _score_without_quality() -> WorkflowScore:
    return WorkflowScore(success_final=True, score_final=0.9)


# ============================================================================
# AUCUNE MÉTRIQUE
# ============================================================================


class TestNoQuality:
    def test_defaults_zero(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[_make_result(_score_without_quality())],
        )
        cell.finalize()
        assert cell.n_quality_measured == 0
        assert cell.pylint_before_mean == 0.0
        assert cell.pylint_delta_mean == 0.0
        assert cell.quality_regressions == 0
        assert cell.complexity_introduced == 0


# ============================================================================
# AVEC MÉTRIQUES
# ============================================================================


class TestWithQuality:
    def test_single_run(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[_make_result(_score_with_quality(6.0, 10.0, "C", "A"))],
        )
        cell.finalize()
        assert cell.n_quality_measured == 1
        assert cell.pylint_before_mean == 6.0
        assert cell.pylint_after_mean == 10.0
        assert cell.pylint_delta_mean == 4.0
        assert cell.quality_improvements == 1
        assert cell.quality_regressions == 0
        # xenon C→A : pas d'introduction de complexité
        assert cell.complexity_introduced == 0

    def test_regression_and_complexity(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[_make_result(_score_with_quality(9.0, 6.0, "A", "C"))],
        )
        cell.finalize()
        assert cell.quality_regressions == 1
        assert cell.complexity_introduced == 1
        assert cell.pylint_delta_mean == -3.0

    def test_mean_over_multiple_runs(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[
                _make_result(_score_with_quality(6.0, 10.0)),
                _make_result(_score_with_quality(5.0, 8.0)),
                _make_result(_score_with_quality(7.0, 9.0)),
            ],
        )
        cell.finalize()
        assert cell.n_quality_measured == 3
        assert cell.pylint_before_mean == 6.0
        assert cell.pylint_after_mean == 9.0
        assert cell.pylint_delta_mean == 3.0

    def test_mixed_quality_and_no_quality(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[
                _make_result(_score_with_quality(6.0, 10.0)),
                _make_result(_score_without_quality()),
                _make_result(_score_with_quality(5.0, 9.0)),
            ],
        )
        cell.finalize()
        # Seuls les 2 runs avec métriques sont comptés
        assert cell.n_quality_measured == 2
        assert cell.pylint_before_mean == 5.5

    def test_partial_metrics_ignored_in_means(self):
        """Un run avec seulement pylint_after ne pollue pas before_mean."""
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[
                _make_result(_score_with_quality(6.0, 10.0)),
                _make_result(_score_with_quality(None, 9.0)),
            ],
        )
        cell.finalize()
        assert cell.n_quality_measured == 2
        assert cell.pylint_before_mean == 6.0  # seulement le 1er
        assert cell.pylint_after_mean == 9.5   # moyenne des 2

    def test_errors_excluded_from_quality(self):
        """Un run en erreur n'apparaît pas dans les moyennes qualité."""
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[
                _make_result(_score_with_quality(6.0, 10.0)),
                _make_result(_score_with_quality(1.0, 2.0), error="crash"),
            ],
        )
        cell.finalize()
        assert cell.n_quality_measured == 1
        assert cell.pylint_before_mean == 6.0


# ============================================================================
# TO_DICT
# ============================================================================


class TestToDict:
    def test_includes_quality_fields(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t",
            runs=[_make_result(_score_with_quality(6.0, 10.0))],
        )
        cell.finalize()
        d = cell.to_dict()
        assert "pylint_before_mean" in d
        assert "pylint_after_mean" in d
        assert "pylint_delta_mean" in d
        assert "quality_regressions" in d
        assert "quality_improvements" in d
        assert "complexity_introduced" in d
        assert "n_quality_measured" in d
        assert d["pylint_delta_mean"] == 4.0
