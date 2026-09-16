# agents/orchestrator/executor/retry/types.py

"""Structures de données internes de la boucle de retry."""

from __future__ import annotations

from typing import Any


class AttemptResult:
    """Résultat d'une tentative de plan."""

    def __init__(self) -> None:
        self.retry_requested: bool = False
        self.successful: bool = False
        self.result: Any = None


class StepOutcome:
    """Résultat d'un step individuel."""

    def __init__(
        self,
        result: Any = None,
        is_terminal: bool = False,
        retry_requested: bool = False,
        meta: dict[str, Any] | None = None,
    ) -> None:
        self.result = result
        self.is_terminal = is_terminal
        self.retry_requested = retry_requested
        self.meta = meta or {}


class VerificationOutcome:
    """Résultat d'une vérification de fix."""

    def __init__(
        self,
        finished: bool = False,
        result: Any = None,
    ) -> None:
        self.finished = finished
        self.result = result


__all__ = ["AttemptResult", "StepOutcome", "VerificationOutcome"]
