# models/core/model_registry.py

from __future__ import annotations
from typing import Dict, Optional
from .base import LLMConfig


class ModelRegistry:
    """
    Stocke les modèles, leurs configs, rôles, tiers, instances, fallback, etc.
    Compatible avec ModelManager + heavy/light.
    """

    def __init__(self):
        self._registry: Dict[str, dict] = {}
        self._current: Optional[str] = None
        self._fallback_order: Dict[str, str] = {}

    def register(self, name, backend, config: LLMConfig, tier, role, extra=None):
        """
        Enregistre un modèle dans le registre.
        extra = dict optionnel (ex: {"heavy": True})
        """
        self._registry[name] = {
            "backend": backend,
            "config": config,
            "instance": None,
            "tier": tier,
            "role": role,
            "fallback": None,
            "last_used": None,
            "extra": extra or {},   # ✔ AJOUTÉ
        }

        if self._current is None:
            self._current = name

    def list(self):
        return list(self._registry.keys())

    def get_entry(self, name):
        if name not in self._registry:
            raise ValueError(f"Unknown model: {name}")
        return self._registry[name]

    def set_current(self, name):
        if name not in self._registry:
            raise ValueError(f"Unknown model: {name}")
        self._current = name

    def get_current_name(self):
        if self._current is None:
            raise RuntimeError("No current model set")
        return self._current

    def get_current_entry(self):
        """
        Retourne l'entrée complète du modèle courant.
        Utilisé par ModelManager + Orchestrateur heavy/light.
        """
        if self._current is None:
            raise RuntimeError("No current model set")
        return self._registry[self._current]

    def set_fallback(self, primary, fallback):
        if primary not in self._registry:
            raise ValueError(f"Unknown model: {primary}")
        if fallback not in self._registry:
            raise ValueError(f"Unknown fallback model: {fallback}")

        self._fallback_order[primary] = fallback
        self._registry[primary]["fallback"] = fallback

    def get_fallback(self, name):
        return self._fallback_order.get(name)
