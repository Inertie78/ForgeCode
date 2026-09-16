# agents/orchestrator/handlers/ast_edit/formatters/rename_symbol.py

"""
Formatter pour l'opération rename_symbol.
"""

from __future__ import annotations

from typing import Any

from .base import build_success_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_rename_symbol(
    output: Any,
    path: str,
    operation: str,
    target: dict[str, Any],
) -> str:
    """
    Formate le résultat de rename_symbol.

    Args:
        output: Résultat brut
        path: Chemin du fichier
        operation: Nom de l'opération
        target: Target du rename

    Returns:
        JSON encodé
    """
    symbol = target.get("symbol", "")
    new_name = target.get("new_name", "")

    formatted = (
        f"Symbol '{symbol}' renamed to "
        f"'{new_name}' in {path}"
    )

    return build_success_json(
        output,
        operation,
        path,
        formatted=formatted,
    )
