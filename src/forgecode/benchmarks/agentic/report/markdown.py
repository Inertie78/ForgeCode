# benchmarks/agentic/report/markdown.py

"""Rendu markdown du rapport agentique."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic
from forgecode.benchmarks.agentic.spec import LLMSpec, load_specs

from .aggregation import aggregate_by_spec, aggregate_by_task
from .alerts import compute_alerts


# ---------------------------------------------------------------------------
# FORMATAGE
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


# ---------------------------------------------------------------------------
# SECTIONS (helpers de render_markdown)
# ---------------------------------------------------------------------------

def _render_header(
    cells: list[CellSummaryAgentic],
    runs: int,
    warmup: int,
    when: datetime,
) -> list[str]:
    """Rend l'en-tête (titre + date + compteurs)."""
    ts = when.strftime("%Y-%m-%d %H:%M")
    n_specs = len({c.spec_id for c in cells})
    n_tasks = len({c.task_id for c in cells})
    return [
        "# Benchmark agentique — ForgeCode",
        "",
        f"**Date** : {ts}",
        f"**Runs par cellule** : {runs} (+ {warmup} warmup)",
        (
            f"**Specs** : {n_specs} | **Tâches** : {n_tasks} | "
            f"**Cellules** : {len(cells)}"
        ),
        "",
    ]


def _render_alerts_section(cells: list[CellSummaryAgentic]) -> list[str]:
    """Rend la section « Alertes »."""
    out: list[str] = ["## 🚨 Alertes", ""]
    for alert in compute_alerts(cells):
        out.append(alert.to_markdown())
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
            "Énergie (Wh) |"
        ),
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in aggregate_by_spec(cells):
        out.append(_render_spec_row(row))
    out.append("")
    return out


def _render_task_section(cells: list[CellSummaryAgentic]) -> list[str]:
    """Rend la section « Détail par tâche »."""
    out: list[str] = ["## 📋 Détail par tâche", ""]
    for task_id, task_cells in aggregate_by_task(cells).items():
        out.append(f"### {task_id}")
        out.append("")
        out.append(
            "| Spec | Pass | Score | Turns | Errors found | "
            "Errors fixed | Reviewer | Debugger |"
        )
        out.append("|---|---|---|---|---|---|---|---|")
        for cell in task_cells:
            if cell.n_runs == 0:
                continue
            reviewer = "—"
            if cell.runs:
                v = cell.runs[-1].score.reviewer_verdict
                if v:
                    reviewer = v
            dbg = "oui" if cell.debugger_used_rate > 0 else "non"
            out.append(
                f"| {cell.spec_id} | "
                f"{_fmt_bool(cell.pass_rate >= 0.5)} | "
                f"{cell.score_mean:.2f} | {cell.turns_mean:.1f} | "
                f"{cell.errors_found_mean:.1f} | "
                f"{cell.errors_fixed_mean:.1f} | "
                f"{reviewer} | {dbg} |"
            )
        out.append("")
    return out


def _resolve_specs(specs: Optional[list[LLMSpec]]) -> list[LLMSpec]:
    """Charge les specs si non fournies, tolère l'échec."""
    if specs is not None:
        return specs
    try:
        return load_specs()
    except Exception:  # noqa: BLE001
        return []


def _render_technical_section(
    specs: Optional[list[LLMSpec]],
) -> list[str]:
    """Rend la section « Détails techniques » (bloc <details>)."""
    resolved = _resolve_specs(specs)
    out: list[str] = [
        "## 🔍 Détails techniques",
        "",
        "<details>",
        "<summary>Configuration des specs</summary>",
        "",
    ]
    if resolved:
        out.append(
            "| spec_id | backend | model_id | device | "
            "n_gpu_layers | n_ctx |"
        )
        out.append("|---|---|---|---|---|---|")
        for spec in resolved:
            out.append(
                f"| {spec.spec_id} | {spec.backend} | {spec.model_id} | "
                f"{spec.device} | {spec.n_gpu_layers} | {spec.n_ctx} |"
            )
    else:
        out.append("_Aucune spec disponible._")
    out.append("")
    out.append("</details>")
    out.append("")
    return out


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------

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
    lines: list[str] = []
    lines.extend(_render_header(cells, runs, warmup, when))
    lines.extend(_render_alerts_section(cells))
    lines.extend(_render_spec_section(cells))
    lines.extend(_render_task_section(cells))
    lines.extend(_render_technical_section(specs))
    return "\n".join(lines)
