# tests/benchmarks/agentic/test_report_quality.py

"""Tests des alertes qualité et formatage delta du rapport."""

from __future__ import annotations

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic
from forgecode.benchmarks.agentic.report import compute_alerts

from forgecode.benchmarks.agentic.report.markdown import _fmt_delta

# ============================================================================
# HELPERS
# ============================================================================


def _cell(
    *,
    regressions: int = 0,
    improvements: int = 0,
    complexity: int = 0,
    n_runs: int = 1,
) -> CellSummaryAgentic:
    c = CellSummaryAgentic(spec_id="s", task_id="t")
    c.n_runs = n_runs
    c.n_errors = 0
    c.quality_regressions = regressions
    c.quality_improvements = improvements
    c.complexity_introduced = complexity
    c.n_quality_measured = (
        n_runs if (regressions or improvements or complexity) else 0
    )
    return c


def _find_alert(cells: list[CellSummaryAgentic], label: str):
    for a in compute_alerts(cells):
        if a.label == label:
            return a
    return None


# ============================================================================
# ALERTE RÉGRESSION
# ============================================================================


class TestQualityRegressionAlert:
    def test_ok_when_no_regression(self):
        alert = _find_alert([_cell()], "Régression qualité")
        assert alert is not None
        assert alert.level == "ok"

    def test_warn_when_regression(self):
        alert = _find_alert([_cell(regressions=1)], "Régression qualité")
        assert alert is not None
        assert alert.level == "warn"


# ============================================================================
# ALERTE COMPLEXITÉ
# ============================================================================


class TestComplexityIntroducedAlert:
    def test_ok_when_no_complexity(self):
        alert = _find_alert([_cell()], "Complexité introduite")
        assert alert is not None
        assert alert.level == "ok"

    def test_warn_when_complexity(self):
        alert = _find_alert([_cell(complexity=1)], "Complexité introduite")
        assert alert is not None
        assert alert.level == "warn"


# ============================================================================
# _fmt_delta
# ============================================================================


class TestFmtDelta:
    def test_none(self):
        assert _fmt_delta(None) == "—"

    def test_improvement(self):
        out = _fmt_delta(2.5)
        assert out.startswith("🟢")
        assert "+2.50" in out

    def test_regression(self):
        out = _fmt_delta(-3.0)
        assert out.startswith("🔴")
        assert "-3.00" in out

    def test_small_delta(self):
        assert _fmt_delta(0.2) == "+0.20"
        assert _fmt_delta(-0.3) == "-0.30"
