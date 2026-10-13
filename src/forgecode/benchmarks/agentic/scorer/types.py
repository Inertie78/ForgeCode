# benchmarks/agentic/scorer/types.py

"""Dataclasses et TypedDicts du scorer agentique."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, TypedDict

from forgecode.benchmarks.agentic.sandbox import SandboxResult

from .quality import QualityMetrics


class _ReviewerSignals(TypedDict):
    """Signaux reviewer calculés à partir du verdict brut."""

    reviewer_verdict: Optional[str]
    reviewer_agrees_with_sandbox: Optional[bool]
    reviewer_false_positive: bool
    reviewer_false_negative: bool


class _AgentsUsed(TypedDict):
    """Flags d'instrumentation des agents (Phase 5)."""

    architect_used: bool
    analysis_used: bool
    debugger_used: bool
    reviewer_used: bool


@dataclass
class WorkflowStep:
    """
    Une étape du workflow (coder, tester, debugger, reviewer…).

    Porte ce que le scorer a besoin de savoir : quel rôle, quel code
    a été produit, et (si l'étape a été exécutée en sandbox) le
    résultat de cette exécution.
    """

    step_name: str
    code: str = ""
    sandbox: Optional[SandboxResult] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_name": self.step_name,
            "code": self.code,
            "sandbox": self.sandbox.to_dict() if self.sandbox else None,
        }


@dataclass
class WorkflowScore:  # pylint: disable=too-many-instance-attributes
    """
    Score agrégé d'un workflow complet.

    Séparé en 4 sections :
        - résultat final : success_final, score_final
        - diagnostic : errors_found_by_step, errors_fixed_by_step,
          false_positives, reviewer_*
        - coût : turns, total_time_s, total_tokens
        - détail : details (par étape)
    """

    # --- Résultat final ---
    success_final: bool = False
    score_final: float = 0.0

    # --- Diagnostic ---
    errors_found_by_step: dict[str, int] = field(default_factory=dict)
    errors_fixed_by_step: dict[str, int] = field(default_factory=dict)
    false_positives: int = 0

    # --- Diagnostic reviewer ---
    reviewer_verdict: Optional[str] = None
    reviewer_agrees_with_sandbox: Optional[bool] = None
    reviewer_false_positive: bool = False
    reviewer_false_negative: bool = False

    # --- Phase 5 : instrumentation agents ---
    architect_used: bool = False
    analysis_used: bool = False
    debugger_used: bool = False
    reviewer_used: bool = False

    # --- Phase 6 : qualité ---
    quality_metrics: Optional[QualityMetrics] = None
    quality_regression: bool = False
    complexity_introduced: bool = False
    quality_improved: bool = False

    # --- Coût ---
    turns: int = 0
    total_time_s: float = 0.0
    total_tokens: int = 0
    total_power_wh: float = 0.0
    power_details: Optional[dict] = None

    # --- Détail ---
    details: list[dict[str, Any]] = field(default_factory=list)

    @property
    def errors_found_total(self) -> int:
        return sum(self.errors_found_by_step.values())

    @property
    def errors_fixed_total(self) -> int:
        return sum(self.errors_fixed_by_step.values())

    def to_dict(self) -> dict[str, Any]:
        return {
            "success_final": self.success_final,
            "score_final": round(self.score_final, 3),
            "errors_found_by_step": dict(self.errors_found_by_step),
            "errors_fixed_by_step": dict(self.errors_fixed_by_step),
            "errors_found_total": self.errors_found_total,
            "errors_fixed_total": self.errors_fixed_total,
            "false_positives": self.false_positives,
            "reviewer_verdict": self.reviewer_verdict,
            "reviewer_agrees_with_sandbox": self.reviewer_agrees_with_sandbox,
            "reviewer_false_positive": self.reviewer_false_positive,
            "reviewer_false_negative": self.reviewer_false_negative,
            "architect_used": self.architect_used,
            "analysis_used": self.analysis_used,
            "debugger_used": self.debugger_used,
            "reviewer_used": self.reviewer_used,
            "turns": self.turns,
            "total_time_s": round(self.total_time_s, 3),
            "total_tokens": self.total_tokens,
            "total_power_wh": self.total_power_wh,
            "power_details": self.power_details,
            "quality_metrics": (
                self.quality_metrics.to_dict()
                if self.quality_metrics is not None
                else None
            ),
            "quality_regression": self.quality_regression,
            "complexity_introduced": self.complexity_introduced,
            "quality_improved": self.quality_improved,
            "details": list(self.details),
        }
