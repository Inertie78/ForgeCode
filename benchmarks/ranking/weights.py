# benchmarks/ranking/weights.py

"""
Poids par profil de classement (à venir).

Profils :
    - quality   : qualité (score, success_rate, errors_fixed)
    - speed     : vitesse (latency, tok_per_s)
    - economy   : coût (tokens, turns)
    - balanced  : équilibré

Chaque profil est un dict {métrique: poids} avec somme = 1.0.

Exemple (profil quality) :
    {
        "score_agentic": 0.30,
        "success_rate":  0.25,
        "score_simple":  0.15,
        "errors_fixed":  0.10,
        "turns_mean":    0.10,
        "latency_s":     0.05,
        "tokens_total":  0.05,
    }
"""

from __future__ import annotations

__all__: list[str] = []
