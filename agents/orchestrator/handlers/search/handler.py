# agents/orchestrator/handlers/search/handler.py

"""
Handler SEARCH - Orchestrateur principal.

Ce module orchestre les 4 étapes du handler :
    1. Extraction des arguments
    2. Récupération du tool
    3. Exécution
    4. Formatage
"""

from __future__ import annotations

from typing import Any

from .args_extractor import extract_search_args
from .executor import execute_search
from .result_formatter import format_search_result
from .tool_provider import get_search_tool


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_search(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Handler SEARCH.

    Orchestre les 4 étapes :
        1. Extraction des arguments
        2. Récupération du tool
        3. Exécution
        4. Formatage

    Args:
        orch: Orchestrateur
        ctx: Contexte (non utilisé mais requis par l'interface)
        step: Step contenant les paramètres de recherche
        meta: Métadonnées

    Returns:
        Chaîne JSON contenant le résultat
    """
    # 1. Extraire les arguments
    args = extract_search_args(step)

    if isinstance(args, str):
        return args

    # 2. Récupérer le tool
    tool = get_search_tool(orch)

    if isinstance(tool, str):
        return tool

    # 3. Exécuter
    result = await execute_search(tool, args, meta)

    # 4. Formater
    return format_search_result(result, args)
