# agents/orchestrator/handlers/ast_edit/handler.py

"""
Handler AST_EDIT - Orchestrateur principal.

Ce module orchestre les 4 étapes du handler :
    1. Extraction des args
    2. Récupération du tool
    3. Exécution
    4. Formatage
"""

from __future__ import annotations

from typing import Any

from .args_extractor import extract_ast_edit_args
from .constants import ERROR_MISSING_PATH
from .error_builder import build_error_json
from .executor import execute_ast_tool
from .result_formatter import format_ast_result
from .tool_provider import get_ast_tool


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_ast_edit(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Handler AST EDIT.

    Responsabilités :
        - renommer des symboles (rename_symbol)
        - extraire des fonctions (extract_functions)
        - trouver des symboles (find_symbol)
        - mapper le code (code_mapper)
        - modifier du code AST (replace_body, insert, delete)

    Orchestre :
        1. Extraction des args
        2. Récupération du tool
        3. Exécution
        4. Formatage
    """
    # 1. Extraire les args
    args = extract_ast_edit_args(step)

    if args is None:
        return build_error_json(ERROR_MISSING_PATH)

    # 2. Récupérer le tool
    provider_result = get_ast_tool(orch)

    if not provider_result.ok:
        return provider_result.get_error()

    # 3. Exécuter
    result = await execute_ast_tool(
        provider_result.tool,
        args,
        meta,
    )

    # 4. Formater
    return format_ast_result(result, args)
