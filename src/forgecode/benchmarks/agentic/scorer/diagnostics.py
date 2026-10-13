# benchmarks/agentic/scorer/diagnostics.py

"""Diagnostics du workflow (errors, false positives, reviewer, agents)."""

from __future__ import annotations

from typing import Any, Optional

from .constants import STEP_DEBUGGER
from .quality import QualityMetrics
from .types import (
    WorkflowStep,
    _AgentsUsed,
    _ReviewerSignals,
)


def _compute_errors(
    steps: list[WorkflowStep],
) -> tuple[dict[str, int], dict[str, int]]:
    """
    Calcule errors_found et errors_fixed par étape.

    Une erreur est "trouvée" quand une sandbox existe et échoue.
    Une erreur est "corrigée" quand une sandbox ultérieure passe.
    """
    found: dict[str, int] = {}
    fixed: dict[str, int] = {}
    last_failed_step: Optional[str] = None

    for step in steps:
        if step.sandbox is None:
            continue
        if not step.sandbox.passed:
            found[step.step_name] = found.get(step.step_name, 0) + 1
            last_failed_step = step.step_name
        elif last_failed_step is not None:
            fixed[last_failed_step] = fixed.get(last_failed_step, 0) + 1
            last_failed_step = None

    return found, fixed


def _compute_false_positives(steps: list[WorkflowStep]) -> int:
    """
    Compte les fois où le debugger a été appelé alors que la sandbox
    précédente passait déjà.
    """
    count = 0
    last_passed: Optional[bool] = None

    for step in steps:
        if step.step_name == STEP_DEBUGGER and last_passed is True:
            count += 1
        if step.sandbox is not None:
            last_passed = step.sandbox.passed

    return count


def _compute_reviewer_signals(
    reviewer_verdict: Any,
    success_final: bool,
    final_step: Optional[WorkflowStep],
) -> _ReviewerSignals:
    """Calcule les 4 signaux reviewer à partir du verdict brut."""
    verdict_norm: Optional[str] = (
        reviewer_verdict if reviewer_verdict in ("ok", "ko") else None
    )
    if verdict_norm is None or final_step is None:
        return {
            "reviewer_verdict": verdict_norm,
            "reviewer_agrees_with_sandbox": None,
            "reviewer_false_positive": False,
            "reviewer_false_negative": False,
        }
    agrees = (verdict_norm == "ok") == success_final
    return {
        "reviewer_verdict": verdict_norm,
        "reviewer_agrees_with_sandbox": agrees,
        "reviewer_false_positive": verdict_norm == "ok" and not success_final,
        "reviewer_false_negative": verdict_norm == "ko" and success_final,
    }


def _compute_agents_used(task: dict[str, Any]) -> _AgentsUsed:
    """Extrait les 4 flags d'instrumentation agents de la tâche."""
    meta_agents = task.get("_meta_agents", {}) or {}
    return {
        "architect_used": bool(meta_agents.get("architect_used", False)),
        "analysis_used": bool(meta_agents.get("analysis_used", False)),
        "debugger_used": bool(meta_agents.get("debugger_used", False)),
        "reviewer_used": bool(meta_agents.get("reviewer_used", False)),
    }


def _compute_quality_fields(
    quality_metrics: Optional[QualityMetrics],
) -> dict[str, Any]:
    """Prépare les 4 champs qualité pour WorkflowScore."""
    return {
        "quality_metrics": quality_metrics,
        "quality_regression": bool(
            quality_metrics and quality_metrics.regressed
        ),
        "complexity_introduced": bool(
            quality_metrics and quality_metrics.complexity_introduced
        ),
        "quality_improved": bool(
            quality_metrics and quality_metrics.improved
        ),
    }
