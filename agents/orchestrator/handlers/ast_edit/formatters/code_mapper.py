# agents/orchestrator/handlers/ast_edit/formatters/code_mapper.py

"""
Formatter pour l'opération code_mapper.
"""

from __future__ import annotations

from typing import Any

from ..constants import CODEBASE_PREFIX
from .base import build_success_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_code_mapper(
    output: Any,
    path: str,
    operation: str,
) -> str:
    """
    Formate le résultat de code_mapper.

    Args:
        output: Structure de codebase
        path: Chemin
        operation: Nom de l'opération

    Returns:
        JSON encodé
    """
    if not isinstance(output, list):
        return build_success_json(
            output,
            operation,
            path,
            formatted="Codebase mapped successfully",
        )

    formatted = _format_codebase(output)

    return build_success_json(
        output,
        operation,
        path,
        formatted=f"Codebase mapped:\n{formatted}",
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _format_codebase(
    items: list[dict[str, Any]],
) -> str:
    """Formate une liste d'éléments de codebase."""
    lines = [
        _format_single_item(item)
        for item in items
    ]

    return "\n".join(lines)


def _format_single_item(
    item: dict[str, Any],
) -> str:
    """Formate un élément de codebase."""
    file_name = item.get("file", "unknown")
    item_type = item.get("type", "file")

    return f"{CODEBASE_PREFIX}{file_name} ({item_type})"
