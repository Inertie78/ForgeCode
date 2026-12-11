# core/agent/types.py

"""Types feuilles de la boucle autonome (aucune dépendance interne).

Extraits d'autonomous_loop.py pour casser un import circulaire :
  core.events.payloads → core.agent.autonomous_loop → orchestrator.planner_flow.iteration
                                                        → core.events.payloads

Budget et LoopResult ne dépendent que de Plan et EvaluationResult (déjà
des feuilles), donc ils peuvent vivre ici sans importer l'orchestrateur.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from forgecode.core.planning.evaluation import EvaluationResult
from forgecode.core.planning.plan import Plan


@dataclass(frozen=True)
class Budget:
    """Limites anti-boucle-infinie pour AutonomousLoop.

    Les trois limites sont conjointes : la première atteinte arrête
    la boucle. Ce sont des bornes supérieures, pas des objectifs.

    Attributes:
        max_iterations: Nombre maximum d'itérations objective-level.
        max_seconds: Durée maximale en secondes (horloge murale).
        max_tokens: Nombre maximum de tokens LLM consommés.
    """

    max_iterations: int = 10
    max_seconds: int = 600
    max_tokens: int = 100_000

    def __post_init__(self) -> None:
        if self.max_iterations < 1:
            raise ValueError(
                f"max_iterations must be >= 1, got {self.max_iterations}"
            )
        if self.max_seconds < 1:
            raise ValueError(
                f"max_seconds must be >= 1, got {self.max_seconds}"
            )
        if self.max_tokens < 1:
            raise ValueError(
                f"max_tokens must be >= 1, got {self.max_tokens}"
            )


@dataclass(frozen=True)
class LoopResult:
    """Résultat immuable d'une exécution d'AutonomousLoop.

    Attributes:
        objective: L'objectif initial, verbatim.
        iterations: Nombre d'itérations réellement effectuées.
        final_satisfied: True si une itération a produit satisfied=True.
        plan_history: Plans produits, dans l'ordre.
        evaluation_history: Verdicts produits, dans l'ordre.
        escalation_reason: Raison de l'escalade si final_satisfied=False.
    """

    objective: str
    iterations: int
    final_satisfied: bool
    plan_history: tuple[Plan, ...] = field(default_factory=tuple)
    evaluation_history: tuple[EvaluationResult, ...] = field(
        default_factory=tuple
    )
    escalation_reason: str = ""


__all__ = ["Budget", "LoopResult"]
