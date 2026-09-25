# benchmarks/ranking/normalizer.py

"""
Normalisation min-max des métriques pour le ranking.

Responsabilités :
    - normaliser une métrique en [0, 1] (min-max)
    - inverser les métriques "moins = mieux"
    - gérer les cas limites (valeurs manquantes, max == min)

Design :
    - min-max : (x - min) / (max - min)
    - inversion : 1 - normalized (pour latency, turns, tokens)
    - max == min → tous à 0.5 (neutre)
    - valeur manquante (None) → 0.0
    - une seule valeur → 0.5 (neutre)
"""

from __future__ import annotations

from typing import Any, Optional, Sequence


# ---------------------------------------------------------------------------
# NORMALISATION
# ---------------------------------------------------------------------------


def min_max_normalize(values: Sequence[float]) -> list[float]:
    """
    Normalise une séquence de valeurs en [0, 1] via min-max.

    Cas limites :
        - séquence vide → []
        - une seule valeur → [0.5]
        - toutes égales → [0.5] * len(values)

    Args:
        values : valeurs brutes (floats)

    Returns:
        Liste de floats dans [0, 1], même longueur.
    """
    if not values:
        return []

    vmin = min(values)
    vmax = max(values)

    if vmax == vmin:
        return [0.5] * len(values)

    return [(v - vmin) / (vmax - vmin) for v in values]


def invert(values: Sequence[float]) -> list[float]:
    """
    Inverse des valeurs normalisées en [0, 1].

    x → 1 - x

    Args:
        values : valeurs dans [0, 1]

    Returns:
        Liste de floats dans [0, 1].
    """
    return [1.0 - v for v in values]


def normalize_metric(
    values: Sequence[Optional[float]],
    *,
    inverted: bool = False,
) -> list[float]:
    """
    Normalise une métrique complète : remplace None par 0.0,
    applique min-max, puis inverse si demandé.

    Args:
        values   : valeurs brutes (None autorisé)
        inverted : True si la métrique est "moins = mieux"

    Returns:
        Liste de floats dans [0, 1], même longueur que values.
    """
    if not values:
        return []

    # Remplacement des None par 0.0 (avant min-max)
    # Note : on garde le 0.0 comme "valeur la plus faible"
    clean = [0.0 if v is None else float(v) for v in values]

    normalized = min_max_normalize(clean)

    if inverted:
        normalized = invert(normalized)

    return normalized


__all__ = [
    "min_max_normalize",
    "invert",
    "normalize_metric",
]
