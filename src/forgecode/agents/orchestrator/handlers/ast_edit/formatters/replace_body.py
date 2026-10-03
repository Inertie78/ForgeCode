# agents/orchestrator/handlers/ast_edit/formatters/replace_body.py

"""
Formatter pour l'opération replace_body.
"""

from __future__ import annotations

from typing import Any

from .base import build_success_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_replace_body(
    output: Any,
    path: str,
    operation: str,
) -> str:
    """
    Formate le résultat de replace_body.

    Args:
        output: Résultat brut
        path: Chemin du fichier
        operation: Nom de l'opération

    Returns:
        JSON encodé
    """
    formatted = f"Function body replaced in {path}"

    return build_success_json(
        output,
        operation,
        path,
        formatted=formatted,
    )
