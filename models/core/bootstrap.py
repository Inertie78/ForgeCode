# models/core/bootstrap.py

from __future__ import annotations

from pathlib import Path

from .model_manager import ModelManager
from .config_loader import load_config
from .model_factory import build_models
from ..fallback.fallback_rules import apply_fallbacks
from ..selection import select_default_model


def load_models_from_config(path: str | Path) -> ModelManager:
    """
    Point d'entrée unique pour charger les modèles à partir d'un fichier de config.

    Orchestration uniquement :
    - charge la config
    - construit les modèles
    - applique les fallbacks
    - choisit le modèle courant
    """
    data = load_config(path)
    mm = build_models(data)
    apply_fallbacks(mm)
    select_default_model(mm)
    return mm
