# agents/orchestrator/executor/step/step_type.py

"""Normalisation et stockage du step courant.

Responsabilité :
    - _normalize_step_type : extraire le type normalisé d'un step
    - _store_last_step     : mémoriser le step dans le contexte
"""

from __future__ import annotations

from typing import Any


def _normalize_step_type(step: dict[str, Any]) -> str:
    """Normalise le type du step.

    Returns:
        Le type en minuscules, strippé, ou "unknown" si absent.
    """
    return str(
        step.get("type") or "unknown"
    ).strip().lower()


def _store_last_step(
    step: dict[str, Any],
    ctx: Any,
) -> None:
    """Stocke le step courant dans le contexte."""
    if hasattr(ctx, "last_step"):
        ctx.last_step = step


__all__ = [
    "_normalize_step_type",
    "_store_last_step",
]
