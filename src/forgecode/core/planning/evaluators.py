# core/planning/evaluators.py

"""Évaluateurs pour la boucle autonome.

- :class:`SemanticEvaluator` (existant) : évalue sémantiquement le diff.
- :class:`NullEvaluator` (nouveau) : no-op, retourne toujours satisfait.

Les deux implémentent structurellement le protocole :class:`Evaluator`,
ce qui permet à ``AutonomousLoop`` de les substituer sans couplage.
"""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from forgecode.core.planning.evaluation import EvaluationResult
from forgecode.core.planning.semantic_evaluator import SemanticEvaluator


class Evaluator(Protocol):
    """Protocole commun aux évaluateurs.

    ``SemanticEvaluator`` et ``NullEvaluator`` l'implémentent
    structurellement (pas d'héritage explicite nécessaire).
    """

    async def evaluate(
        self,
        objective: str,
        diff: str,
        tests_passed: bool,
        workspace: Path | None = None,
    ) -> EvaluationResult:
        """Évalue si un résultat satisfait un objectif."""
        ...


class NullEvaluator:
    """Évaluateur no-op : retourne toujours ``satisfied=True``.

    Utilisé par le mode ``auto`` (planner + steps, sans gate sémantique)
    pour que ``AutonomousLoop`` n'ait pas à connaître la différence.
    """

    async def evaluate(
        self,
        objective: str,
        diff: str,
        tests_passed: bool,
        workspace: Path | None = None,
    ) -> EvaluationResult:
        """Retourne toujours une évaluation satisfaite."""
        return EvaluationResult(
            satisfied=True,
            reasons=("null evaluator: auto mode skips semantic gate",),
            confidence=1.0,
            examples_run=(),
        )


__all__ = ["Evaluator", "NullEvaluator", "SemanticEvaluator"]
