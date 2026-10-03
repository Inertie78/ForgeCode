# agents/specialized/planner/validators/control.py

"""
Validator pour les steps de contrôle.

Responsabilité unique : normaliser un step 'review', 'test' ou 'finish'.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_control_step(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalise un step review, test ou finish.

    Ces steps n'ont besoin que de leur type.

    Args:
        step: Step à normaliser

    Returns:
        Step normalisé (avec uniquement le type)
    """
    return {
        "type": step["type"],
    }
