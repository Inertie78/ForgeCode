# agents/orchestrator/handlers/ast_edit/formatters/find_symbol.py

"""
Formatter pour l'opération find_symbol.
"""

from __future__ import annotations

from typing import Any

from .base import build_success_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_find_symbol(
    output: Any,
    path: str,
    operation: str,
) -> str:
    """
    Formate le résultat de find_symbol.

    Args:
        output: Dict avec symbol, file, line
        path: Chemin du fichier
        operation: Nom de l'opération

    Returns:
        JSON encodé
    """
    if not isinstance(output, dict):
        return build_success_json(output, operation, path)

    formatted = _format_symbol(output)

    return build_success_json(
        output,
        operation,
        path,
        formatted=formatted,
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _format_symbol(
    output: dict[str, Any],
) -> str:
    """Formate le symbole trouvé."""
    symbol = output.get("symbol", "")
    file_path = output.get("file", "")
    line = output.get("line", "?")

    return (
        f"Symbol '{symbol}' found in "
        f"{file_path} at line {line}"
    )
