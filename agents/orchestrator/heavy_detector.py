# agents/orchestrator/heavy_detector.py

from __future__ import annotations

from typing import Any


def is_heavy_model(model_manager: Any | None) -> bool:
    """
    Retourne True si le modèle courant est marqué heavy
    dans la configuration.
    """
    if not model_manager:
        return False

    current = model_manager.get_current_entry()
    if not current:
        return False

    extra = current.get("extra", {})
    return bool(extra.get("heavy", False))
