# benchmarks/agentic/harness/summary.py

"""CellSummaryAgentic : résumé statistique d'une cellule (spec × tâche)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from forgecode.benchmarks.agentic.workflow_llm import WorkflowResult

from .stats import (
    _mean_attr,
    _mean_optional,
    _mean_or_zero,
    _rate,
    _stdev_or_zero,
)


@dataclass
class CellSummaryAgentic:  # pylint: disable=too-many-instance-attributes
    """
    Résumé statistique d'une cellule (spec × tâche).

    Contient les runs bruts + les stats agrégées calculées par
    finalize(). Si aucun run valide, finalize laisse les stats à 0.
    """

    spec_id: str
    task_id: str
    backend: str = ""
    device: str = ""

    runs: list[WorkflowResult] = field(default_factory=list)

    # Stats agrégées (calculées dans finalize())
    n_runs: int = 0
    n_errors: int = 0
    pass_rate: float = 0.0
    score_mean: float = 0.0
    score_stdev: float = 0.0

    turns_mean: float = 0.0
    errors_found_mean: float = 0.0
    errors_fixed_mean: float = 0.0
    false_positives_mean: float = 0.0

    reviewer_ok_rate: float = 0.0
    reviewer_agreement_rate: float = 0.0
    debugger_used_rate: float = 0.0
    markdown_stripped_rate: float = 0.0

    total_time_mean_s: float = 0.0
    total_power_mean_wh: float = 0.0

    # --- Phase 6 : qualité (optionnelle, agrégée si présente) ---
    pylint_before_mean: float = 0.0
    pylint_after_mean: float = 0.0
    pylint_delta_mean: float = 0.0
    quality_regressions: int = 0
    quality_improvements: int = 0
    complexity_introduced: int = 0
    n_quality_measured: int = 0

    # ------------------------------------------------------------------
    # FINALIZE
    # ------------------------------------------------------------------

    def finalize(self) -> None:
        """Calcule les stats agrégées à partir des runs."""
        self.n_runs = len(self.runs)
        self.n_errors = sum(1 for r in self.runs if r.error)

        valid = [r for r in self.runs if r.error is None]
        if not valid:
            return

        score_objs = [r.score for r in valid]
        self._finalize_scores(valid)
        self._finalize_errors_turns(score_objs)
        self._finalize_reviewer_debugger(valid)
        self._finalize_time_power(score_objs)
        self._finalize_quality(score_objs)

    def _finalize_scores(self, valid: list[WorkflowResult]) -> None:
        """Score global + pass rate + écart-type."""
        scores = [r.score.score_final for r in valid]
        self.score_mean = _mean_or_zero(scores)
        self.score_stdev = _stdev_or_zero(scores)
        self.pass_rate = _rate(valid, lambda r: r.score.success_final)

    def _finalize_errors_turns(self, score_objs: list[Any]) -> None:
        """Compteurs d'erreurs, de tours, false positives."""
        self.turns_mean = _mean_attr(score_objs, "turns")
        self.errors_found_mean = _mean_attr(
            score_objs, "errors_found_total"
        )
        self.errors_fixed_mean = _mean_attr(
            score_objs, "errors_fixed_total"
        )
        self.false_positives_mean = _mean_attr(
            score_objs, "false_positives"
        )

    def _finalize_reviewer_debugger(
        self, valid: list[WorkflowResult]
    ) -> None:
        """Reviewer, debugger, markdown strippé."""
        self.reviewer_ok_rate = _rate(
            valid, lambda r: r.score.reviewer_verdict == "ok"
        )

        reviewer_agrees = [
            r for r in valid
            if r.score.reviewer_agrees_with_sandbox is not None
        ]
        if reviewer_agrees:
            self.reviewer_agreement_rate = _rate(
                reviewer_agrees,
                lambda r: bool(r.score.reviewer_agrees_with_sandbox),
            )
        else:
            self.reviewer_agreement_rate = 1.0

        self.debugger_used_rate = _rate(
            valid,
            lambda r: any(s.step_name == "debugger" for s in r.steps),
        )

        self.markdown_stripped_rate = _rate(
            valid,
            lambda r: any(
                s.sandbox is not None and s.sandbox.markdown_stripped
                for s in r.steps
            ),
        )

    def _finalize_time_power(self, score_objs: list[Any]) -> None:
        """Temps total moyen + puissance moyenne."""
        self.total_time_mean_s = _mean_attr(score_objs, "total_time_s")

        power_values = [
            s.total_power_wh for s in score_objs
            if s.total_power_wh and s.total_power_wh > 0
        ]
        self.total_power_mean_wh = (
            _mean_or_zero(power_values) if power_values else 0.0
        )

    def _finalize_quality(self, score_objs: list[Any]) -> None:
        """Agrège les métriques qualité (aucune si absentes)."""
        quality_scores = [
            s for s in score_objs if s.quality_metrics is not None
        ]
        self.n_quality_measured = len(quality_scores)

        if not quality_scores:
            return

        self._apply_quality_means(quality_scores)
        self._apply_quality_counters(quality_scores)

    def _apply_quality_means(self, scores: list[Any]) -> None:
        """Calcule les 3 moyennes pylint."""
        metrics = [s.quality_metrics for s in scores]
        self.pylint_before_mean = _mean_optional(
            [m.pylint_before for m in metrics]
        )
        self.pylint_after_mean = _mean_optional(
            [m.pylint_after for m in metrics]
        )
        self.pylint_delta_mean = _mean_optional(
            [m.pylint_delta for m in metrics]
        )

    def _apply_quality_counters(self, scores: list[Any]) -> None:
        """Calcule les 3 compteurs qualité."""
        self.quality_regressions = sum(
            1 for s in scores if s.quality_regression
        )
        self.quality_improvements = sum(
            1 for s in scores if s.quality_improved
        )
        self.complexity_introduced = sum(
            1 for s in scores if s.complexity_introduced
        )

    # ------------------------------------------------------------------
    # SERIALISATION
    # ------------------------------------------------------------------

    def to_dict(self, include_runs: bool = False) -> dict[str, Any]:
        d: dict[str, Any] = {
            "spec_id": self.spec_id,
            "task_id": self.task_id,
            "backend": self.backend,
            "device": self.device,
            "n_runs": self.n_runs,
            "n_errors": self.n_errors,
            "pass_rate": round(self.pass_rate, 3),
            "score_mean": round(self.score_mean, 3),
            "score_stdev": round(self.score_stdev, 3),
            "turns_mean": round(self.turns_mean, 2),
            "errors_found_mean": round(self.errors_found_mean, 2),
            "errors_fixed_mean": round(self.errors_fixed_mean, 2),
            "false_positives_mean": round(self.false_positives_mean, 2),
            "reviewer_ok_rate": round(self.reviewer_ok_rate, 3),
            "reviewer_agreement_rate": round(
                self.reviewer_agreement_rate, 3
            ),
            "debugger_used_rate": round(self.debugger_used_rate, 3),
            "markdown_stripped_rate": round(
                self.markdown_stripped_rate, 3
            ),
            "pylint_before_mean": round(self.pylint_before_mean, 2),
            "pylint_after_mean": round(self.pylint_after_mean, 2),
            "pylint_delta_mean": round(self.pylint_delta_mean, 3),
            "quality_regressions": self.quality_regressions,
            "quality_improvements": self.quality_improvements,
            "complexity_introduced": self.complexity_introduced,
            "n_quality_measured": self.n_quality_measured,
            "total_time_mean_s": round(self.total_time_mean_s, 3),
            "total_power_mean_wh": self.total_power_mean_wh,
        }
        if include_runs:
            d["runs"] = [r.to_dict() for r in self.runs]
        return d
    