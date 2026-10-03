# agents/orchestrator/handlers/read/result_formatter.py

"""
Formatage du résultat de lecture en JSON.

Responsabilité unique : transformer un résultat brut
en JSON structuré.
"""

from __future__ import annotations

import json
from typing import Any

from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_read_result(
    result: Any,
    path: str,
) -> str:
    """
    Formate le résultat de lecture en JSON.

    Gère 3 cas :
        1. Exception
        2. Résultat avec 'success' (ToolResult)
        3. Résultat legacy

    Args:
        result: Résultat brut
        path: Chemin du fichier

    Returns:
        JSON encodé
    """
    # Cas 1 : Exception
    if isinstance(result, Exception):
        return build_error_json(str(result), path=path)

    # Cas 2 : Sans attribut 'success' (legacy)
    if not hasattr(result, "success"):
        return _format_legacy(result, path)

    # Cas 3 : Avec attribut 'success'
    return _format_standard(result, path)


# ---------------------------------------------------------------------------
# FORMATTERS
# ---------------------------------------------------------------------------

def _format_legacy(
    result: Any,
    path: str,
) -> str:
    """Formate un résultat legacy (sans success)."""
    return json.dumps(
        {
            "success": True,
            "content": result,
            "path": path,
        },
        ensure_ascii=False,
    )


def _format_standard(
    result: Any,
    path: str,
) -> str:
    """Formate un ToolResult standard."""
    if result.success:
        return _format_success(result.output, path)

    return _format_failure(result.error, path)


def _format_success(
    content: Any,
    path: str,
) -> str:
    """Formate un succès."""
    return json.dumps(
        {
            "success": True,
            "content": content,
            "path": path,
        },
        ensure_ascii=False,
    )


def _format_failure(
    error: str | None,
    path: str,
) -> str:
    """Formate un échec."""
    return json.dumps(
        {
            "success": False,
            "error": error,
            "path": path,
        },
        ensure_ascii=False,
    )
