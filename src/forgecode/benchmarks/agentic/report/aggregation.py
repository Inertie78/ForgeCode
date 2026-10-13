# benchmarks/agentic/report/aggregation.py

"""Agrégation des cellules par spec et par tâche."""

from __future__ import annotations

from typing import Any, Optional

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic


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
        "power_mean_wh": power_mean,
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
