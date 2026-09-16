# models/selection/scoring/base_score.py

import time


class BaseScore:
    """
    Score statique basé sur :
    - tier
    - backend
    - taille du modèle
    - GPU
    - dernière utilisation
    """

    def __init__(self, hardware: dict):
        self.hw = hardware

    def compute(self, entry: dict) -> float:
        extra = entry["config"].extra or {}
        score = 0.0

        # Tier
        tier = entry.get("tier", "core")
        if tier == "core":
            score += 3
        elif tier == "heavy":
            score += 2
        elif tier == "ephemeral":
            score += 1

        # Backend
        backend = entry["backend"]
        if backend == "llama_cpp":
            score += 3
        elif backend == "ollama":
            score += 2.5

        # Taille du modèle
        size = extra.get("size_gb", 7)
        score -= size * 0.1

        # GPU
        if self.hw["has_gpu"] and backend in ("llama_cpp", "ollama"):
            score += 2

        # Dernière utilisation
        last = entry.get("last_used")
        if last:
            age = time.time() - last
            score -= min(age / 300, 2)

        return score
