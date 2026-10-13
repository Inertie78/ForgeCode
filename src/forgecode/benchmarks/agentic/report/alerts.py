# benchmarks/agentic/report/alerts.py

"""Alertes du rapport agentique (9 signaux fixes)."""

from __future__ import annotations

from dataclasses import dataclass

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic

from .constants import (
    THRESHOLD_DEBUGGER_USED,
    THRESHOLD_ERRORS_UNFIXED,
    THRESHOLD_FALSE_POSITIVES,
    THRESHOLD_LOW_SCORE_TASK,
    THRESHOLD_MARKDOWN_STRIPPED,
    THRESHOLD_REVIEWER_DISAGREEMENT,
    THRESHOLD_REVIEWER_FALSE_POSITIVE,
    THRESHOLD_SANDBOX_TIMEOUT,
)


@dataclass
class Alert:
    """Signal d'alerte avec action associée."""

    level: str          # "warn" | "ok"
    label: str
    detail: str
    action: str = ""

    def to_markdown(self) -> str:
        icon = "⚠️" if self.level == "warn" else "✅"
        base = f"- {icon} **{self.label}** : {self.detail}"
        if self.action and self.level == "warn":
            base += f" → *{self.action}*"
        return base


# ---------------------------------------------------------------------------
# HELPERS UTILITAIRES
# ---------------------------------------------------------------------------

def _ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _sum_rate(cells: list[CellSummaryAgentic], rate_attr: str) -> int:
    """Somme pondérée d'un taux par le nombre de runs."""
    return sum(int(getattr(c, rate_attr) * c.n_runs) for c in cells)


def _format_rate(rate: float, threshold: float) -> str:
    """Formate un taux avec le seuil entre parenthèses si dépassé."""
    if rate > threshold:
        return f"{rate:.0%} (> {threshold:.0%})"
    return f"{rate:.0%}"


def _make_alert(
    label: str,
    rate: float,
    threshold: float,
    action: str,
    *,
    detail_suffix: str = "",
) -> Alert:
    """Construit une Alert warn/ok standardisée."""
    is_warn = rate > threshold
    detail = _format_rate(rate, threshold) + detail_suffix
    return Alert(
        level="warn" if is_warn else "ok",
        label=label,
        detail=detail,
        action=action if is_warn else "",
    )


# ---------------------------------------------------------------------------
# HELPERS D'ALERTE (1 par signal)
# ---------------------------------------------------------------------------

def _alert_markdown_stripped(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 1 : markdown strippé."""
    md_runs = _sum_rate(cells, "markdown_stripped_rate")
    md_rate = _ratio(md_runs, total_runs)
    return _make_alert(
        "Markdown strippé",
        md_rate,
        THRESHOLD_MARKDOWN_STRIPPED,
        "Revoir le prompt coder (demande « sans markdown » trop faible)",
    )


def _alert_reviewer_disagreement(
    cells: list[CellSummaryAgentic],
) -> Alert:
    """Alerte 2 : désaccord reviewer/sandbox (mode llm uniquement)."""
    cells_with_reviewer = [
        c for c in cells
        if any(r.score.reviewer_verdict is not None for r in c.runs)
    ]
    if cells_with_reviewer:
        agree_runs = sum(
            int(c.reviewer_agreement_rate * c.n_runs)
            for c in cells_with_reviewer
        )
        total_with_reviewer = sum(c.n_runs for c in cells_with_reviewer)
        disagree_rate = 1.0 - _ratio(agree_runs, total_with_reviewer)
    else:
        disagree_rate = 0.0
    return _make_alert(
        "Désaccord reviewer/sandbox",
        disagree_rate,
        THRESHOLD_REVIEWER_DISAGREEMENT,
        "Désactiver le reviewer ou revoir son prompt",
    )


def _alert_reviewer_false_positives(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 2a : reviewer=ok / sandbox=ko."""
    fp_runs = sum(
        int(
            sum(1 for r in c.runs if r.score.reviewer_false_positive)
            / max(c.n_runs, 1) * c.n_runs
        )
        for c in cells
    )
    fp_rate = _ratio(fp_runs, total_runs)
    return _make_alert(
        "Reviewer faux positifs",
        fp_rate,
        THRESHOLD_REVIEWER_FALSE_POSITIVE,
        "Le reviewer valide du code qui échoue — revoir son prompt",
    )


def _alert_reviewer_false_negatives(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 2b : reviewer=ko / sandbox=ok."""
    fn_runs = sum(
        int(
            sum(
                1 for r in c.runs
                if (
                    r.score.reviewer_verdict == "ko"
                    and r.score.success_final
                )
            ) / max(c.n_runs, 1) * c.n_runs
        )
        for c in cells
    )
    fn_rate = _ratio(fn_runs, total_runs)
    return _make_alert(
        "Reviewer faux négatifs",
        fn_rate,
        THRESHOLD_REVIEWER_FALSE_POSITIVE,
        "Le reviewer rejette du code qui passe — revoir son prompt",
    )


def _alert_debugger_false_positives(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 3 : false positives debugger."""
    fp_runs = sum(int(c.false_positives_mean * c.n_runs) for c in cells)
    fp_rate = _ratio(fp_runs, total_runs)
    return _make_alert(
        "False positives debugger",
        fp_rate,
        THRESHOLD_FALSE_POSITIVES,
        "Vérifier l'early stop du debugger (sandbox.passed ignoré ?)",
    )


def _alert_debugger_used(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 4 : debugger utilisé."""
    dbg_runs = _sum_rate(cells, "debugger_used_rate")
    dbg_rate = _ratio(dbg_runs, total_runs)
    return _make_alert(
        "Debugger utilisé",
        dbg_rate,
        THRESHOLD_DEBUGGER_USED,
        "Coder à améliorer (rate trop souvent du premier coup)",
    )


def _alert_sandbox_timeout(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 5 : timeout sandbox."""
    timeout_runs = sum(
        int(
            sum(
                1
                for r in c.runs
                for s in r.steps
                if s.sandbox is not None and s.sandbox.timed_out
            ) / max(c.n_runs, 1) * c.n_runs
        )
        for c in cells
    )
    timeout_rate = _ratio(timeout_runs, total_runs)
    return _make_alert(
        "Timeout sandbox",
        timeout_rate,
        THRESHOLD_SANDBOX_TIMEOUT,
        "Code LLM boucle, ou timeout trop serré (10 s)",
    )


def _alert_errors_unfixed(cells: list[CellSummaryAgentic]) -> Alert:
    """Alerte 6 : erreurs non corrigées."""
    total_found = sum(int(c.errors_found_mean * c.n_runs) for c in cells)
    total_fixed = sum(int(c.errors_fixed_mean * c.n_runs) for c in cells)
    unfixed_rate = (
        1.0 - _ratio(total_fixed, total_found) if total_found else 0.0
    )
    detail_suffix = (
        f" ({total_fixed}/{total_found})"
        if unfixed_rate <= THRESHOLD_ERRORS_UNFIXED else ""
    )
    return _make_alert(
        "Erreurs non corrigées",
        unfixed_rate,
        THRESHOLD_ERRORS_UNFIXED,
        "Debugger inefficace, ou tâches trop dures",
        detail_suffix=detail_suffix,
    )


def _alert_low_score_tasks(cells: list[CellSummaryAgentic]) -> Alert:
    """Alerte 7 : score faible (< 0.5) sur une ou plusieurs cellules."""
    low_score_tasks: list[str] = [
        f"{cell.spec_id}×{cell.task_id}"
        for cell in cells
        if cell.n_runs and cell.score_mean < THRESHOLD_LOW_SCORE_TASK
    ]
    if not low_score_tasks:
        return Alert("ok", "Score faible (< 0.5)", "aucune", "")
    preview = ", ".join(low_score_tasks[:3])
    if len(low_score_tasks) > 3:
        preview += "…"
    return Alert(
        "warn",
        "Score faible (< 0.5)",
        f"{len(low_score_tasks)} cellule(s) : {preview}",
        "Tâche mal spécifiée, ou modèle inadapté",
    )


def _alert_quality_regression(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 8 : régression qualité (pylint baisse)."""
    regressions = sum(c.quality_regressions for c in cells)
    rate = _ratio(regressions, total_runs)
    return _make_alert(
        label="Régression qualité",
        rate=rate,
        threshold=0.0,  # toute régression = alerte
        action="Vérifier les patches qui dégradent pylint",
    )


def _alert_complexity_introduced(
    cells: list[CellSummaryAgentic],
    total_runs: int,
) -> Alert:
    """Alerte 9 : complexité introduite (nouveau bloc > B)."""
    introduced = sum(c.complexity_introduced for c in cells)
    rate = _ratio(introduced, total_runs)
    return _make_alert(
        label="Complexité introduite",
        rate=rate,
        threshold=0.0,
        action="Vérifier les blocs > B (radon cc)",
    )


# ---------------------------------------------------------------------------
# CALCUL DES ALERTES
# ---------------------------------------------------------------------------

def compute_alerts(cells: list[CellSummaryAgentic]) -> list[Alert]:
    """
    Calcule les 9 alertes à partir des cellules.

    Chaque alerte est booléenne (warn/ok) et porte une action si warn.
    """
    total_runs = sum(c.n_runs for c in cells)
    if total_runs == 0:
        return [
            Alert(
                "warn",
                "Aucun run",
                "0 run exécuté",
                "Vérifier les specs",
            )
        ]

    return [
        _alert_markdown_stripped(cells, total_runs),
        _alert_reviewer_disagreement(cells),
        _alert_reviewer_false_positives(cells, total_runs),
        _alert_reviewer_false_negatives(cells, total_runs),
        _alert_debugger_false_positives(cells, total_runs),
        _alert_debugger_used(cells, total_runs),
        _alert_sandbox_timeout(cells, total_runs),
        _alert_errors_unfixed(cells),
        _alert_low_score_tasks(cells),
        _alert_quality_regression(cells, total_runs),
        _alert_complexity_introduced(cells, total_runs),
    ]
