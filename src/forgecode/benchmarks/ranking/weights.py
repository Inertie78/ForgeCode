# benchmarks/ranking/weights.py

"""
Poids par profil de classement.

Chaque profil est un dict {métrique: poids} dont la somme vaut 1.0.
Les poids sont des constantes : pas de configuration utilisateur,
pour garantir la reproductibilité du classement.

Profils :
    - quality   : qualité > tout (défaut)
    - speed     : vitesse maximale
    - economy   : coût minimal
    - balanced  : équilibré

Convention :
    - Les métriques "moins = mieux" (latency_s, turns_mean,
      tokens_total) sont normalisées inversées par le normalizer.
      Les poids restent positifs.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# PROFILS
# ---------------------------------------------------------------------------

PROFILES: dict[str, dict[str, float]] = {
    # --- Quality : la qualité prime, le coût est secondaire ---
    "quality": {
        "score_agentic": 0.30,
        "success_rate": 0.25,
        "score_simple": 0.15,
        "errors_fixed_mean": 0.10,
        "turns_mean": 0.10,       # inversé
        "latency_s": 0.05,        # inversé
        "tokens_total": 0.05,     # inversé
    },
    # --- Speed : la latence et le débit priment ---
    "speed": {
        "latency_s": 0.40,        # inversé
        "tok_per_s": 0.30,
        "turns_mean": 0.15,       # inversé
        "score_agentic": 0.10,
        "score_simple": 0.05,
    },
    # --- Economy : minimiser tokens et tours ---
    "economy": {
        "tokens_total": 0.40,     # inversé
        "turns_mean": 0.30,       # inversé
        "latency_s": 0.15,        # inversé
        "score_agentic": 0.10,
        "success_rate": 0.05,
    },
    # --- Balanced : compromis ---
    "balanced": {
        "score_agentic": 0.25,
        "success_rate": 0.20,
        "latency_s": 0.15,        # inversé
        "turns_mean": 0.15,       # inversé
        "score_simple": 0.10,
        "tok_per_s": 0.10,
        "tokens_total": 0.05,     # inversé
    },
}

DEFAULT_PROFILE = "quality"

# Métriques "moins = mieux" (à inverser par le normalizer)
INVERTED_METRICS: frozenset[str] = frozenset({
    "latency_s",
    "turns_mean",
    "tokens_total",
})


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


def load_weights(profile: str = DEFAULT_PROFILE) -> dict[str, float]:
    """
    Charge les poids d'un profil.

    Args:
        profile : nom du profil (défaut : "quality")

    Returns:
        Dict {métrique: poids} dont la somme vaut 1.0.

    Raises:
        ValueError : si le profil est inconnu.
    """
    if profile not in PROFILES:
        available = ", ".join(sorted(PROFILES))
        raise ValueError(
            f"Unknown profile '{profile}'. Available: {available}"
        )
    return dict(PROFILES[profile])


def is_inverted(metric: str) -> bool:
    """Indique si une métrique est 'moins = mieux'."""
    return metric in INVERTED_METRICS


def list_profiles() -> list[str]:
    """Liste les profils disponibles (triés)."""
    return sorted(PROFILES)


__all__ = [
    "PROFILES",
    "INVERTED_METRICS",
    "DEFAULT_PROFILE",
    "load_weights",
    "is_inverted",
    "list_profiles",
]
