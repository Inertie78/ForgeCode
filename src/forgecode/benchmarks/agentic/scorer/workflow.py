# benchmarks/agentic/scorer/workflow.py

"""API publique : score_workflow."""

from __future__ import annotations

from typing import Any, Optional

from .constants import DEFAULT_THRESHOLD
from .criteria import _compute_score_final
from .diagnostics import (
    _compute_agents_used,
    _compute_errors,
    _compute_false_positives,
    _compute_quality_fields,
    _compute_reviewer_signals,
)
from .quality import QualityMetrics
from .types import WorkflowScore, WorkflowStep


def _find_final_step(steps: list[WorkflowStep]) -> Optional[WorkflowStep]:
    """Dernière étape du workflow qui porte une sandbox."""
    final_step: Optional[WorkflowStep] = None
    for step in steps:
        if step.sandbox is not None:
            final_step = step
    return final_step


def _build_details(steps: list[WorkflowStep]) -> list[dict[str, Any]]:
    """Construit le détail par étape (pour WorkflowScore.details)."""
    details: list[dict[str, Any]] = []
    for step in steps:
        entry: dict[str, Any] = {
            "step_name": step.step_name,
            "code_length": len(step.code),
        }
        if step.sandbox is not None:
            entry["sandbox_passed"] = step.sandbox.passed
            entry["sandbox_duration_s"] = round(step.sandbox.duration_s, 3)
            entry["sandbox_timed_out"] = step.sandbox.timed_out
            entry["markdown_stripped"] = step.sandbox.markdown_stripped
            entry["external_passed"] = step.sandbox.external_passed
            entry["power_wh"] = step.sandbox.power_wh
            entry["power_details"] = step.sandbox.power_details
        details.append(entry)
    return details


def _compute_power(
    steps: list[WorkflowStep],
    task: dict[str, Any],
) -> tuple[float, Optional[dict]]:
    """
    Calcule (total_power_wh, power_details).

    Priorité à la mesure du workflow complet (task["_total_power_wh"]),
    fallback sur la somme des sandbox.
    """
    total_power_wh = float(task.get("_total_power_wh", 0.0))
    power_details = task.get("_power_details")

    if not total_power_wh:
        total_power_wh = sum(
            s.sandbox.power_wh or 0.0
            for s in steps
            if s.sandbox is not None
        )
        for step in steps:
            if step.sandbox and step.sandbox.power_details:
                power_details = step.sandbox.power_details
                break

    return total_power_wh, power_details


def score_workflow(
    steps: list[WorkflowStep],
    task: dict[str, Any],
    *,
    threshold: float = DEFAULT_THRESHOLD,
) -> WorkflowScore:
    """
    Score un workflow complet.

    Args:
        steps     : étapes du workflow (coder, tester, debugger, reviewer…)
        task      : dict de la tâche (expected, _meta_agents, _quality_metrics…)
        threshold : seuil (conservé pour compat API, non utilisé ici)

    Returns:
        WorkflowScore agrégé.
    """
    if not steps:
        return WorkflowScore()

    final_step = _find_final_step(steps)
    quality_metrics = QualityMetrics.from_dict(task.get("_quality_metrics"))

    success_final, score_final = _compute_score_final(
        final_step, task, quality_metrics,
    )

    errors_found, errors_fixed = _compute_errors(steps)
    false_positives = _compute_false_positives(steps)

    total_time_s = sum(
        s.sandbox.duration_s for s in steps if s.sandbox is not None
    )
    total_tokens = int(task.get("_total_tokens", 0) or 0)

    total_power_wh, power_details = _compute_power(steps, task)
    details = _build_details(steps)

    reviewer_signals = _compute_reviewer_signals(
        task.get("_reviewer_verdict"),
        success_final,
        final_step,
    )
    agents_used = _compute_agents_used(task)

    return WorkflowScore(
        success_final=success_final,
        score_final=score_final,
        errors_found_by_step=errors_found,
        errors_fixed_by_step=errors_fixed,
        false_positives=false_positives,
        turns=len(steps),
        total_time_s=total_time_s,
        total_tokens=total_tokens,
        total_power_wh=total_power_wh,
        power_details=power_details,
        details=details,
        **reviewer_signals,
        **agents_used,
        **_compute_quality_fields(quality_metrics),
    )
