# src/forgecode/benchmarks/ranking/ranker.py

"""
Calcul du classement pondéré + recommandations par profil.

Fonctions principales :
    rank(cells, profile="quality") -> list[RankedModel]
    recommend(cells, profiles=None) -> list[Recommendation]

Étapes de rank() :
    1. Charger les poids du profil
    2. Normaliser chaque métrique (min-max, inversion)
    3. Calculer le score composite par cellule
    4. Trier par score décroissant
    5. Retourner la liste classée

Design :
    - RankedCell  = input (métriques brutes + identité)
    - RankedModel = output de rank() (rang + composite + contributions)
    - Recommendation = output de recommend() (top par profil)
    - ranker PUR : il ne charge rien depuis le disque, il reçoit tout
    - jointure simple/agentique : à la charge de l'appelant (loader)
    - canonical_id : identité sémantique du modèle (cross-benchmark)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from forgecode.benchmarks.ranking.normalizer import normalize_metric
from forgecode.benchmarks.ranking.weights import (
    DEFAULT_PROFILE,
    is_inverted,
    list_profiles,
    load_weights,
)


# ---------------------------------------------------------------------------
# TYPES
# ---------------------------------------------------------------------------


@dataclass
class RankedCell:
    """
    Métriques brutes d'une spec (input du ranker).

    Toutes les métriques sont optionnelles : le ranker gère les
    manquantes (→ 0.0 avant normalisation).

    Identité :
        - spec_id      : identifiant complet de la config
        - canonical_id : identité modèle+quant (cross-benchmark)
        - backend      : moteur d'inférence (ollama, llama_cpp, ...)
        - device       : gpu / cpu / auto
    """

    spec_id: str

    # Identité canonique (pour jointure cross-benchmark)
    canonical_id: str = ""
    backend: str = ""
    device: str = ""

    # --- Simple ---
    score_simple: float = 0.0
    latency_s: float = 0.0
    tok_per_s: float = 0.0

    # --- Agentique ---
    score_agentic: float = 0.0
    success_rate: float = 0.0
    turns_mean: float = 0.0
    tokens_total: int = 0
    errors_fixed_mean: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "canonical_id": self.canonical_id,
            "backend": self.backend,
            "device": self.device,
            "score_simple": self.score_simple,
            "latency_s": self.latency_s,
            "tok_per_s": self.tok_per_s,
            "score_agentic": self.score_agentic,
            "success_rate": self.success_rate,
            "turns_mean": self.turns_mean,
            "tokens_total": self.tokens_total,
            "errors_fixed_mean": self.errors_fixed_mean,
        }

    def get(self, metric: str) -> float:
        """Accès par nom à une métrique (0.0 si manquante)."""
        return float(getattr(self, metric, 0.0) or 0.0)


@dataclass
class RankedModel:
    """
    Résultat du classement pour une cellule.

    Contient :
        - le rang (1 = meilleur)
        - le score composite
        - la contribution de chaque métrique au composite
        - la cellule brute (pour audit)
    """

    rank: int
    spec_id: str
    canonical_id: str = ""
    composite: float = 0.0
    contributions: dict[str, float] = field(default_factory=dict)
    raw: Optional[RankedCell] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "spec_id": self.spec_id,
            "canonical_id": self.canonical_id,
            "composite": round(self.composite, 4),
            "contributions": {
                k: round(v, 4) for k, v in self.contributions.items()
            },
            "raw": self.raw.to_dict() if self.raw else None,
        }


@dataclass
class Recommendation:
    """
    Modèle recommandé pour un profil donné.

    Produit par recommend() : le top 1 de chaque profil.
    """

    profile: str
    label: str
    spec_id: str
    canonical_id: str = ""
    composite: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile": self.profile,
            "label": self.label,
            "spec_id": self.spec_id,
            "canonical_id": self.canonical_id,
            "composite": round(self.composite, 4),
        }


# Libellés humains par profil (pour les recommandations et le rapport)
PROFILE_LABELS: dict[str, str] = {
    "quality": "Qualité maximale",
    "speed": "Vitesse maximale",
    "economy": "Coût minimal",
    "balanced": "Équilibré",
}


# ---------------------------------------------------------------------------
# SCORE COMPOSITE
# ---------------------------------------------------------------------------


def _normalize_all_metrics(
    cells: list[RankedCell],
    profile: str,
) -> dict[str, list[float]]:
    """
    Normalise toutes les métriques du profil sur l'ensemble des cellules.

    Returns:
        {métrique: [valeur_normalisée pour chaque cellule]}
    """
    weights = load_weights(profile)
    normalized: dict[str, list[float]] = {}

    for metric in weights:
        raw_values = [cell.get(metric) for cell in cells]
        normalized[metric] = normalize_metric(
            raw_values,
            inverted=is_inverted(metric),
        )

    return normalized


def _compute_composite(
    weights: dict[str, float],
    normalized: dict[str, list[float]],
    index: int,
) -> tuple[float, dict[str, float]]:
    """
    Calcule le composite pour la cellule d'index `index`.

    Returns:
        (composite, contributions)
    """
    contributions: dict[str, float] = {}
    composite = 0.0

    for metric, weight in weights.items():
        value = normalized[metric][index]
        contribution = weight * value
        contributions[metric] = contribution
        composite += contribution

    return composite, contributions


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def rank(
    cells: list[RankedCell],
    profile: str = DEFAULT_PROFILE,
) -> list[RankedModel]:
    """
    Classe les cellules par score composite décroissant.

    Args:
        cells   : cellules à classer (input pur)
        profile : nom du profil ("quality", "speed", "economy", "balanced")

    Returns:
        Liste de RankedModel triée par composite décroissant.
        Les rangs sont 1-indexés (1 = meilleur).

    Raises:
        ValueError : si le profil est inconnu.
    """
    if not cells:
        return []

    weights = load_weights(profile)
    normalized = _normalize_all_metrics(cells, profile)

    # Calcul des composites
    scored: list[tuple[float, dict[str, float], RankedCell]] = []
    for i, cell in enumerate(cells):
        composite, contributions = _compute_composite(
            weights, normalized, i
        )
        scored.append((composite, contributions, cell))

    # Tri par composite décroissant (stable)
    scored.sort(key=lambda t: t[0], reverse=True)

    # Construction des RankedModel
    results: list[RankedModel] = []
    for rank_idx, (composite, contributions, cell) in enumerate(
        scored, start=1
    ):
        results.append(
            RankedModel(
                rank=rank_idx,
                spec_id=cell.spec_id,
                canonical_id=cell.canonical_id,
                composite=composite,
                contributions=contributions,
                raw=cell,
            )
        )

    return results


def recommend(
    cells: list[RankedCell],
    profiles: Optional[list[str]] = None,
) -> list[Recommendation]:
    """
    Pour chaque profil, retourne le modèle en tête du classement.

    Args:
        cells    : cellules à classer
        profiles : profils à considérer (None → tous)

    Returns:
        Liste de Recommendation (une par profil, dans l'ordre demandé).
        Vide si cells est vide.
    """
    if not cells:
        return []

    if profiles is None:
        profiles = list_profiles()

    recommendations: list[Recommendation] = []
    for profile in profiles:
        ranked = rank(cells, profile=profile)
        if not ranked:
            continue
        top = ranked[0]
        recommendations.append(
            Recommendation(
                profile=profile,
                label=PROFILE_LABELS.get(profile, profile),
                spec_id=top.spec_id,
                canonical_id=top.canonical_id,
                composite=top.composite,
            )
        )

    return recommendations


__all__ = [
    "RankedCell",
    "RankedModel",
    "Recommendation",
    "PROFILE_LABELS",
    "rank",
    "recommend",
]
