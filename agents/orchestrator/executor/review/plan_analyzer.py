# agents/orchestrator/executor/review/plan_analyzer.py

"""
Analyse d'un plan pour détecter la présence d'édits.

Responsabilité unique : déterminer si un plan contient
au moins un step qui modifie des fichiers.
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    EDIT_STEP_TYPES,
    EDIT_TOOLS,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def plan_has_edits(
    plan: dict[str, Any] | None,
) -> bool:
    """
    Détermine si un plan contient des steps d'édition.

    Un plan a des edits si au moins un step a :
        - un type dans EDIT_STEP_TYPES ("edit", "ast_edit")
        - OU un tool dans EDIT_TOOLS (write_file, etc.)

    Args:
        plan: Plan à analyser

    Returns:
        True si le plan contient des edits
    """
    # ------------------------------------------------------
    # VALIDATION (inline pour le narrowing de type)
    # ------------------------------------------------------

    if plan is None:
        return False

    if not isinstance(plan, dict):
        return False

    # ------------------------------------------------------
    # STEPS
    # ------------------------------------------------------

    steps = plan.get("steps") or []

    if not isinstance(steps, list):
        return False

    # ------------------------------------------------------
    # SCAN
    # ------------------------------------------------------

    for step in steps:
        if _step_is_edit(step):
            return True

    return False


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _step_is_edit(step: Any) -> bool:
    """Vérifie si un step est un edit."""
    if not isinstance(step, dict):
        return False

    if step.get("type") in EDIT_STEP_TYPES:
        return True

    if step.get("tool") in EDIT_TOOLS:
        return True

    return False
