# agents/orchestrator/handlers/edit/error_builder.py

"""
Construction des messages d'erreur JSON.
"""

from __future__ import annotations

import json
from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_error_json(
    message: str,
    *,
    error_type: str | None = None,
    **extra: Any,
) -> str:
    """
    Construit un JSON d'erreur standardisé.

    Args:
        message: Message d'erreur
        error_type: Type d'erreur (optionnel)
        **extra: Champs supplémentaires

    Returns:
        Chaîne JSON
    """
    data: dict[str, Any] = {"error": message}

    if error_type is not None:
        data["error_type"] = error_type

    data.update(extra)

    return json.dumps(data, ensure_ascii=False)
