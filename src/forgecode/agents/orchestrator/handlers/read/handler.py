# agents/orchestrator/handlers/read/handler.py

"""
Handler READ - Orchestrateur principal.

Ce module orchestre les 5 étapes du handler :
    1. Extraction du path
    2. Récupération du tool
    3. Exécution
    4. Formatage
"""

from __future__ import annotations

from typing import Any

from .args_extractor import (
    build_missing_path_error,
    extract_read_path,
)
from .executor import execute_read_tool
from .result_formatter import format_read_result
from .tool_provider import get_read_tool


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_read(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Handler READ.

    Responsabilités :
        - lire le contenu d'un fichier
        - retourner le contenu en JSON

    Orchestre :
        1. Extraction du path
        2. Récupération du tool
        3. Exécution
        4. Formatage
    """
    # 1. Extraire le path
    path = extract_read_path(step)

    if path is None:
        return build_missing_path_error()

    # 2. Récupérer le tool
    provider_result = get_read_tool(orch)

    if not provider_result.ok:
        # get_error() garantit un str (pas str | None)
        return provider_result.get_error()

    # 3. Exécuter
    result = await execute_read_tool(
        provider_result.tool,
        path,
        meta,
    )

    # 4. Formater
    return format_read_result(result, path)
