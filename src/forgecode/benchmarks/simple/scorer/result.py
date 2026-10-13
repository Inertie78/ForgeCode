# benchmarks/simple/scorer/result.py

"""Résultat d'un scoring."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ScoreResult:
    """Résultat d'un scoring."""

    score: float = 0.0
    passed: bool = False
    details: dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "passed": self.passed,
            "details": self.details,
            "error": self.error,
        }
