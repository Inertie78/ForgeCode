# benchmarks/agentic/report.py

"""
Rapport markdown du benchmark agentique.

Transforme une liste de CellSummaryAgentic en rapport lisible :
    - alertes (seuils fixes, actions associées)
    - résumé par spec (navigation)
    - détail par tâche (décision)
    - détails techniques (specs, configs)

Écrit aussi :
    - benchmarks/agentic/report.md          (dernier run, écrasé)
    - benchmarks/agentic/runs/<ts>.json     (archive horodatée)
    - benchmarks/agentic/runs/current.json  (symlink vers le dernier)

Responsabilités :
    - détecter les signaux d'alerte (9 seuils fixes)
    - agréger les cellules par spec et par tâche
    - rendre le markdown
    - persister le rapport + le dump JSON

Ne fait pas :
    - exécuter le benchmark (voir harness.py)
    - scorer un workflow (voir scorer.py)
    - le CLI (voir run.py)

Design :
    - alertes = booléen + action, pas de top-N
    - résumé par spec pour naviguer, détail par tâche pour décider
    - fichier unique (report.md) + archives horodatées (runs/*.json)
    - symlink runs/current.json pour les outils de comparaison
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic
from forgecode.benchmarks.agentic.spec import LLMSpec, load_specs


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

AGENTIC_DIR = Path(__file__).parent
REPORT_PATH = AGENTIC_DIR / "report.md"
RUNS_DIR = AGENTIC_DIR / "runs"
CURRENT_JSON = RUNS_DIR / "current.json"

# Seuils d'alerte (fixes, validés)
THRESHOLD_MARKDOWN_STRIPPED = 0.20
THRESHOLD_REVIEWER_DISAGREEMENT = 0.15
THRESHOLD_FALSE_POSITIVES = 0.10
THRESHOLD_DEBUGGER_USED = 0.50
THRESHOLD_SANDBOX_TIMEOUT = 0.05
THRESHOLD_ERRORS_UNFIXED = 0.30
THRESHOLD_LOW_SCORE_TASK = 0.50
THRESHOLD_REVIEWER_FALSE_POSITIVE = 0.15


# ---------------------------------------------------------------------------
# ALERTES
# ---------------------------------------------------------------------------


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
        total_with_reviewer = sum(
            c.n_runs for c in cells_with_reviewer
        )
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


def _alert_errors_unfixed(
    cells: list[CellSummaryAgentic],
) -> Alert:
    """Alerte 6 : erreurs non corrigées."""
    total_found = sum(
        int(c.errors_found_mean * c.n_runs) for c in cells
    )
    total_fixed = sum(
        int(c.errors_fixed_mean * c.n_runs) for c in cells
    )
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


def _alert_low_score_tasks(
    cells: list[CellSummaryAgentic],
) -> Alert:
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


# ---------------------------------------------------------------------------
# AGRÉGATION
# ---------------------------------------------------------------------------

def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0

def _aggregate_quality(
    group: list[CellSummaryAgentic],
) -> tuple[Optional[float], int]:
    """Agrège les colonnes qualité d'un groupe de cellules."""
    measured = [c for c in group if c.n_quality_measured > 0]
    pylint_delta = (
        _mean([c.pylint_delta_mean for c in measured])
        if measured else None
    )
    regressions = sum(c.quality_regressions for c in group)
    return pylint_delta, regressions

def _build_spec_row(
    spec_id: str,
    group: list[CellSummaryAgentic],
) -> dict[str, Any]:
    """Construit une ligne agrégée pour une spec."""
    first = group[0]
    pylint_delta, regressions = _aggregate_quality(group)
    power_mean = _mean(
        [c.total_power_mean_wh for c in group if c.total_power_mean_wh]
    )
    return {
        "spec_id": spec_id,
        "backend": first.backend,
        "device": first.device,
        "pass_rate": _mean([c.pass_rate for c in group]),
        "score": _mean([c.score_mean for c in group]),
        "turns": _mean([c.turns_mean for c in group]),
        "debugger_used": _mean([c.debugger_used_rate for c in group]),
        "reviewer_ok": _mean([c.reviewer_ok_rate for c in group]),
        "reviewer_agree": _mean(
            [c.reviewer_agreement_rate for c in group]
        ),
        "pylint_delta": pylint_delta,
        "regressions": regressions,
        "power_mean_wh": power_mean,   # ← NOUVEAU
    }



def aggregate_by_spec(
    cells: list[CellSummaryAgentic],
) -> list[dict[str, Any]]:
    """
    Agrège les cellules par spec_id.

    Retourne une liste triée par spec_id.
    """
    by_spec: dict[str, list[CellSummaryAgentic]] = {}
    for cell in cells:
        by_spec.setdefault(cell.spec_id, []).append(cell)

    rows: list[dict[str, Any]] = []
    for spec_id, group in sorted(by_spec.items()):
        if sum(c.n_runs for c in group) == 0:
            continue
        rows.append(_build_spec_row(spec_id, group))

    return rows

def aggregate_by_task(
    cells: list[CellSummaryAgentic],
) -> dict[str, list[CellSummaryAgentic]]:
    """Retourne {task_id: [cellules triées par spec_id]}."""
    by_task: dict[str, list[CellSummaryAgentic]] = {}
    for cell in cells:
        by_task.setdefault(cell.task_id, []).append(cell)

    for task_id, task_cells in by_task.items():
        task_cells.sort(key=lambda c: c.spec_id)
        by_task[task_id] = task_cells

    return dict(sorted(by_task.items()))


# ---------------------------------------------------------------------------
# RENDU MARKDOWN
# ---------------------------------------------------------------------------


def _fmt_pct(x: float) -> str:
    return f"{x:.0%}"


def _fmt_bool(x: bool) -> str:
    return "✅" if x else "❌"


def _fmt_delta(delta: Optional[float]) -> str:
    """Formate un delta pylint avec signe et couleur emoji."""
    if delta is None:
        return "—"
    if delta > 0.5:
        return f"🟢 +{delta:.2f}"
    if delta < -0.5:
        return f"🔴 {delta:.2f}"
    return f"{delta:+.2f}"

def _render_spec_section(
    cells: list[CellSummaryAgentic],
) -> list[str]:
    """Rend la section markdown « Résumé par spec »."""
    out: list[str] = [
        "## 📊 Résumé par spec",
        "",
        (
            "| Spec | Backend | Device | Pass rate | Score | Turns | "
            "Debugger | Reviewer OK | Accord | Pylint Δ | Régressions | "
            "Énergie (Wh) |"   # ← NOUVEAU
        ),
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in aggregate_by_spec(cells):
        out.append(_render_spec_row(row))
    out.append("")
    return out


def _render_spec_row(row: dict[str, Any]) -> str:
    """Rend une ligne de tableau pour une spec."""
    power_str = (
        f"{row.get('power_mean_wh', 0):.3f}"
        if row.get("power_mean_wh") else "—"
    )
    return (
        f"| {row['spec_id']} | {row['backend']} | {row['device']} | "
        f"{_fmt_pct(row['pass_rate'])} | {row['score']:.2f} | "
        f"{row['turns']:.1f} | {_fmt_pct(row['debugger_used'])} | "
        f"{_fmt_pct(row['reviewer_ok'])} | "
        f"{_fmt_pct(row['reviewer_agree'])} | "
        f"{_fmt_delta(row.get('pylint_delta'))} | "
        f"{row.get('regressions', 0)} | "
        f"{power_str} |"
    )

def render_markdown(
    cells: list[CellSummaryAgentic],
    *,
    specs: Optional[list[LLMSpec]] = None,
    runs: int = 1,
    warmup: int = 0,
    generated_at: Optional[datetime] = None,
) -> str:
    """
    Rend le rapport markdown complet.

    Args:
        cells        : cellules du benchmark
        specs        : specs utilisées (pour la section technique)
        runs         : nombre de runs mesurés
        warmup       : nombre de warmups
        generated_at : date (défaut : maintenant)

    Returns:
        Le rapport en markdown.
    """
    when = generated_at or datetime.now()
    ts = when.strftime("%Y-%m-%d %H:%M")
    n_specs = len({c.spec_id for c in cells})
    n_tasks = len({c.task_id for c in cells})

    lines: list[str] = []
    lines.append("# Benchmark agentique — ForgeCode")
    lines.append("")
    lines.append(f"**Date** : {ts}")
    lines.append(f"**Runs par cellule** : {runs} (+ {warmup} warmup)")
    lines.append(
        f"**Specs** : {n_specs} | **Tâches** : {n_tasks} | "
        f"**Cellules** : {len(cells)}"
    )
    lines.append("")

    # --- Alertes ---
    lines.append("## 🚨 Alertes")
    lines.append("")
    for alert in compute_alerts(cells):
        lines.append(alert.to_markdown())
    lines.append("")

    # --- Résumé par spec ---
    lines.extend(_render_spec_section(cells))

    # --- Détail par tâche ---
    lines.append("## 📋 Détail par tâche")
    lines.append("")
    by_task = aggregate_by_task(cells)
    for task_id, task_cells in by_task.items():
        lines.append(f"### {task_id}")
        lines.append("")
        lines.append(
            "| Spec | Pass | Score | Turns | Errors found | "
            "Errors fixed | Reviewer | Debugger |"
        )
        lines.append(
            "|---|---|---|---|---|---|---|---|"
        )
        for cell in task_cells:
            if cell.n_runs == 0:
                continue
            reviewer = "—"
            if cell.runs:
                v = cell.runs[-1].score.reviewer_verdict
                if v:
                    reviewer = v
            dbg = "oui" if cell.debugger_used_rate > 0 else "non"
            lines.append(
                f"| {cell.spec_id} | "
                f"{_fmt_bool(cell.pass_rate >= 0.5)} | "
                f"{cell.score_mean:.2f} | {cell.turns_mean:.1f} | "
                f"{cell.errors_found_mean:.1f} | "
                f"{cell.errors_fixed_mean:.1f} | "
                f"{reviewer} | {dbg} |"
            )
        lines.append("")

    # --- Détails techniques ---
    lines.append("## 🔍 Détails techniques")
    lines.append("")
    lines.append("<details>")
    lines.append("<summary>Configuration des specs</summary>")
    lines.append("")
    if specs is None:
        try:
            specs = load_specs()
        except Exception:  # noqa: BLE001
            specs = []

    if specs:
        lines.append(
            "| spec_id | backend | model_id | device | n_gpu_layers | n_ctx |"
        )
        lines.append("|---|---|---|---|---|---|")
        for spec in specs:
            lines.append(
                f"| {spec.spec_id} | {spec.backend} | {spec.model_id} | "
                f"{spec.device} | {spec.n_gpu_layers} | {spec.n_ctx} |"
            )
    else:
        lines.append("_Aucune spec disponible._")
    lines.append("")
    lines.append("</details>")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# PERSISTANCE
# ---------------------------------------------------------------------------


def _build_json_payload(
    cells: list[CellSummaryAgentic],
    runs: int,
    warmup: int,
    generated_at: datetime,
) -> dict[str, Any]:
    """Construit le dump JSON horodaté."""
    return {
        "generated_at": generated_at.isoformat(timespec="seconds"),
        "runs": runs,
        "warmup": warmup,
        "n_cells": len(cells),
        "cells": [c.to_dict(include_runs=True) for c in cells],
    }


def save_report(
    cells: list[CellSummaryAgentic],
    *,
    runs: int = 1,
    warmup: int = 0,
    report_path: Path = REPORT_PATH,
    runs_dir: Path = RUNS_DIR,
    specs: Optional[list[LLMSpec]] = None,
    generated_at: Optional[datetime] = None,
) -> tuple[Path, Path]:
    """
    Sauvegarde le rapport markdown + le dump JSON horodaté.

    Écrit :
        - report_path           (écrasé)
        - runs_dir/<ts>.json    (archive)
        - runs_dir/current.json (symlink vers l'archive)

    Returns:
        (chemin_du_markdown, chemin_du_json_horodaté)
    """
    when = generated_at or datetime.now()

    # --- Markdown ---
    md = render_markdown(
        cells,
        specs=specs,
        runs=runs,
        warmup=warmup,
        generated_at=when,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(md, encoding="utf-8")

    # --- JSON horodaté ---
    runs_dir.mkdir(parents=True, exist_ok=True)
    ts = when.strftime("%Y-%m-%d_%H%M%S")
    json_path = runs_dir / f"{ts}.json"
    payload = _build_json_payload(cells, runs, warmup, when)
    json_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # --- Symlink current.json ---
    current = runs_dir / "current.json"
    try:
        if current.is_symlink() or current.exists():
            current.unlink()
        os.symlink(json_path.name, current)
    except (OSError, NotImplementedError):
        # Fallback : copie si symlink indisponible
        current.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return report_path, json_path


__all__ = [
    "Alert",
    "compute_alerts",
    "aggregate_by_spec",
    "aggregate_by_task",
    "render_markdown",
    "save_report",
    "REPORT_PATH",
    "RUNS_DIR",
    "CURRENT_JSON",
    "THRESHOLD_MARKDOWN_STRIPPED",
    "THRESHOLD_REVIEWER_DISAGREEMENT",
    "THRESHOLD_FALSE_POSITIVES",
    "THRESHOLD_DEBUGGER_USED",
    "THRESHOLD_SANDBOX_TIMEOUT",
    "THRESHOLD_ERRORS_UNFIXED",
    "THRESHOLD_LOW_SCORE_TASK",
    "THRESHOLD_REVIEWER_FALSE_POSITIVE",
]
