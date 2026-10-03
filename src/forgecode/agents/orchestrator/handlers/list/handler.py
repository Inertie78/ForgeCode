# agents/orchestrator/handlers/list/handler.py

"""
Handler LIST - Orchestrateur principal.

Ce module orchestre les 4 étapes du handler :
    1. Extraction des args
    2. Récupération du tool
    3. Exécution
    4. Formatage
"""

from __future__ import annotations

from typing import Any

from .args_extractor import extract_list_args
from .executor import execute_list_tool
from .result_formatter import format_list_result
from .tool_provider import get_list_tool


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_list(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Handler LIST.

    Responsabilités :
        - lister les fichiers dans la sandbox
        - retourner la liste formatée en JSON

    Orchestre :
        1. Extraction des args
        2. Récupération du tool
        3. Exécution
        4. Formatage
    """
    # 1. Extraire les args
    args = extract_list_args(step)

    # 2. Récupérer le tool
    provider_result = get_list_tool(orch)

    if not provider_result.ok:
        return provider_result.get_error()

    # 3. Exécuter
    result = await execute_list_tool(
        provider_result.tool,
        args,
        meta,
    )

    # 4. Formater
    return format_list_result(result, args["path"])
