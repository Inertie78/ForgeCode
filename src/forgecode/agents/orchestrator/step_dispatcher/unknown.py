# agents/orchestrator/step_dispatcher/unknown.py

"""Gestion des step_types inconnus."""

from __future__ import annotations

from typing import Any


def unknown_step(
    meta: dict[str, Any],
    step_type: str | None,
) -> dict[str, Any]:
    """Retourne un résultat d'erreur pour un step_type inconnu."""
    meta.setdefault(
        "timeline",
        [],
    ).append(
        f"[Warning] Unknown step type: {step_type}"
    )

    return {
        "success": False,
        "error": f"Unknown step type: {step_type}",
    }


__all__ = ["unknown_step"]
