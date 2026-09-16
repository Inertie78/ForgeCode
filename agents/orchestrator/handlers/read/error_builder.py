# agents/orchestrator/handlers/read/error_builder.py

"""
Construction des messages d'erreur JSON.

Responsabilité unique : sérialiser une erreur en JSON.
"""

from __future__ import annotations

import json
from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_error_json(
    message: str,
    path: str | None = None,
) -> str:
    """
    Construit un JSON d'erreur standardisé.

    Args:
        message: Message d'erreur
        path: Chemin optionnel

    Returns:
        Chaîne JSON encodée
    """
    data: dict[str, Any] = {"error": message}

    if path is not None:
        data["path"] = path

    return json.dumps(data, ensure_ascii=False)
