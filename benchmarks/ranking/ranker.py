# benchmarks/ranking/ranker.py

"""
Calcul du classement pondéré (à venir).

Fonction principale :
    def rank(cells, profile="quality") -> list[RankedModel]

Étapes :
    1. Charger les poids du profil
    2. Normaliser chaque métrique (min-max)
    3. Calculer le score composite par modèle
    4. Trier par score décroissant
    5. Retourner la liste classée

Gestion des cas limites :
    - valeurs manquantes → 0
    - division par zéro → 0.5
    - un seul modèle → tous à 0.5
"""

from __future__ import annotations

__all__: list[str] = []
