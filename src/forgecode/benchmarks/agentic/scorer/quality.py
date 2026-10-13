# benchmarks/agentic/scorer/quality.py

"""Métriques qualité (pylint/xenon) du scorer agentique."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .constants import QUALITY_REGRESSION_THRESHOLD


@dataclass
class QualityMetrics:
    """
    Métriques qualité mesurées avant/après le workflow.

    Alimenté par workflow_orch (via task["_quality_metrics"]).
    Optional : absence → score qualité non applicable.
    """

    pylint_before: Optional[float] = None
    pylint_after: Optional[float] = None
    xenon_rank_before: Optional[str] = None
    xenon_rank_after: Optional[str] = None

    @property
    def pylint_delta(self) -> Optional[float]:
        """Différence pylint after - before, None si incomplet."""
        if self.pylint_before is None or self.pylint_after is None:
            return None
        return round(self.pylint_after - self.pylint_before, 3)

    @property
    def improved(self) -> bool:
        """True si le pylint s'est amélioré de > 0.5."""
        delta = self.pylint_delta
        return delta is not None and delta > QUALITY_REGRESSION_THRESHOLD

    @property
    def regressed(self) -> bool:
        """True si le pylint a baissé de > 0.5."""
        delta = self.pylint_delta
        return delta is not None and delta < -QUALITY_REGRESSION_THRESHOLD

    @property
    def complexity_introduced(self) -> bool:
        """True si la complexité a augmenté (rank after > rank before)."""
        if self.xenon_rank_before is None or self.xenon_rank_after is None:
            return False
        try:
            before = "ABCDEF".index(self.xenon_rank_before)
            after = "ABCDEF".index(self.xenon_rank_after)
        except ValueError:
            return False
        return after > before

    @property
    def score(self) -> float:
        """
        Score [0, 1] de la dimension qualité.

        Règles :
            1.0 : pylint_after >= 10.0 ET xenon_after <= B
            0.5 : un seul des deux critères satisfait
            0.0 : aucun (ou données manquantes)
        """
        if self.pylint_after is None or self.xenon_rank_after is None:
            return 0.0

        pylint_ok = self.pylint_after >= 10.0
        xenon_ok = self.xenon_rank_after in ("A", "B")

        if pylint_ok and xenon_ok:
            return 1.0
        if pylint_ok or xenon_ok:
            return 0.5
        return 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "pylint_before": self.pylint_before,
            "pylint_after": self.pylint_after,
            "pylint_delta": self.pylint_delta,
            "xenon_rank_before": self.xenon_rank_before,
            "xenon_rank_after": self.xenon_rank_after,
            "improved": self.improved,
            "regressed": self.regressed,
            "complexity_introduced": self.complexity_introduced,
            "score": self.score,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "QualityMetrics | None":
        """Reconstruit un QualityMetrics depuis un dict, None si vide."""
        if not isinstance(data, dict) or not data:
            return None
        return cls(
            pylint_before=data.get("pylint_before"),
            pylint_after=data.get("pylint_after"),
            xenon_rank_before=data.get("xenon_rank_before"),
            xenon_rank_after=data.get("xenon_rank_after"),
        )
    