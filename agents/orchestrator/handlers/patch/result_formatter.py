# agents/orchestrator/handlers/patch/result_formatter.py

"""
Formatage du résultat final du handler PATCH.

Responsabilité unique : sérialiser le résultat en JSON.
"""

from __future__ import annotations

import json
from typing import Any


# ---------------------------------------------------------------------------
# TYPES SÉRIALISABLES
# ---------------------------------------------------------------------------

SERIALIZABLE_TYPES: tuple[type, ...] = (
    dict,
    list,
    str,
    int,
    float,
    bool,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_patch_result(result: Any) -> str:
    """
    Formate le résultat du pipeline en JSON.

    Si le résultat n'est pas sérialisable directement,
    il est converti en string.

    Args:
        result: Résultat brut du pipeline

    Returns:
        JSON encodé
    """
    if _is_serializable(result):
        return json.dumps(result, ensure_ascii=False)

    return json.dumps(
        {"result": str(result)},
        ensure_ascii=False,
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _is_serializable(result: Any) -> bool:
    """Vérifie si un objet est sérialisable JSON."""
    return isinstance(result, SERIALIZABLE_TYPES)
