# agents/orchestrator/handlers/search/error_builder.py

"""
Construction des messages d'erreur JSON.

Ce module est séparé pour éviter les imports circulaires
entre args_extractor, tool_provider et result_formatter.
"""

from __future__ import annotations

import json
from typing import Any


def build_error_json(
    message: str,
    path: str | None = None,
    query: str | None = None,
) -> str:
    """
    Construit un JSON d'erreur standardisé.

    Args:
        message: Message d'erreur principal
        path: Chemin optionnel de la recherche
        query: Requête optionnelle de la recherche

    Returns:
        Chaîne JSON encodée
    """
    data: dict[str, Any] = {"error": message}

    if path is not None:
        data["path"] = path

    if query is not None:
        data["query"] = query

    return json.dumps(data, ensure_ascii=False)
