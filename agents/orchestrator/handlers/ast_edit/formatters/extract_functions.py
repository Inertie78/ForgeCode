# agents/orchestrator/handlers/ast_edit/formatters/extract_functions.py

"""
Formatter pour l'opération extract_functions.
"""

from __future__ import annotations

from typing import Any

from ..constants import FUNCTION_PREFIX
from .base import build_success_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_extract_functions(
    output: Any,
    path: str,
    operation: str,
) -> str:
    """
    Formate le résultat de extract_functions.

    Args:
        output: Liste de fonctions
        path: Chemin du fichier
        operation: Nom de l'opération

    Returns:
        JSON encodé
    """
    if not isinstance(output, list):
        return build_success_json(output, operation, path)

    formatted = _format_functions(output)

    return build_success_json(
        output,
        operation,
        path,
        formatted=(
            f"Functions extracted from {path}:\n{formatted}"
        ),
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _format_functions(
    functions: list[dict[str, Any]],
) -> str:
    """Formate une liste de fonctions."""
    lines = [
        _format_single_function(func)
        for func in functions
    ]

    return "\n".join(lines)


def _format_single_function(
    func: dict[str, Any],
) -> str:
    """Formate une fonction."""
    name = func.get("name", "unknown")
    line_start = func.get("line_start", "?")

    return f"{FUNCTION_PREFIX}{name} (line {line_start})"
