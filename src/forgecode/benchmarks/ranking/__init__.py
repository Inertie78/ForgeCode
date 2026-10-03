# benchmarks/ranking/__init__.py

"""
Classement pondéré ForgeCode.

Agrège les métriques des benchmarks (simple + agentique) en un
score composite pondéré par profil.

Profils disponibles :
    - quality   : qualité > tout (par défaut)
    - speed     : vitesse maximale
    - economy   : coût minimal
    - balanced  : équilibré

Métriques utilisées :
    - score_simple        (benchmark simple)
    - score_agentic       (benchmark agentique)
    - success_rate        (benchmark agentique)
    - turns_mean          (benchmark agentique, inversé)
    - latency_s           (les deux, inversé)
    - tok_per_s           (les deux)
    - tokens_total        (les deux, inversé)

Formule :
    composite = Σ (weight_i × normalized_i)

Normalisation :
    - min-max sur l'ensemble des modèles
    - inversion pour les métriques "moins = mieux"

API publique (à venir) :
    - profiles.get_profile(name)    → poids par profil
    - weights.load_weights(name)    → poids
    - normalizer.normalize(...)     → normalisation
    - ranker.rank(cells, profile)   → classement
    - report.render(ranking)        → rapport markdown

Pour lancer (à venir) :
    python -m benchmarks.ranking.run
"""

from __future__ import annotations

__all__: list[str] = []
