# agents/orchestrator/handlers/list/result_formatter.py

"""
Formatage du résultat de list en JSON.

Responsabilité unique : transformer un résultat brut
en JSON structuré.
"""

from __future__ import annotations

import json
from typing import Any

from .constants import (
    FILE_PREFIX,
    FILES_HEADER_TEMPLATE,
)
from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_list_result(
    result: Any,
    path: str,
) -> str:
    """
    Formate le résultat de list en JSON.

    Gère 4 cas :
        1. Exception
        2. Résultat sans 'success' (legacy)
        3. Résultat success=False
        4. Résultat success=True (liste ou non-liste)

    Args:
        result: Résultat brut
        path: Chemin listé

    Returns:
        JSON encodé
    """
    # Cas 1 : Exception
    if isinstance(result, Exception):
        return build_error_json(str(result), path=path)

    # Cas 2 : Sans attribut 'success'
    if not hasattr(result, "success"):
        return _format_legacy(result, path)

    # Cas 3 : Échec
    if not result.success:
        return _format_failure(result.error, path)

    # Cas 4 : Succès
    return _format_success(result.output, path)


# ---------------------------------------------------------------------------
# FORMATTERS
# ---------------------------------------------------------------------------

def _format_legacy(
    result: Any,
    path: str,
) -> str:
    """Formate un résultat legacy."""
    return json.dumps(
        {
            "success": True,
            "files": result,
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


def _format_success(
    files: Any,
    path: str,
) -> str:
    """Formate un succès."""
    if not isinstance(files, list):
        return _format_non_list(files, path)

    return _format_file_list(files, path)


def _format_non_list(
    files: Any,
    path: str,
) -> str:
    """Formate un résultat non-liste."""
    return json.dumps(
        {
            "success": True,
            "files": files,
            "path": path,
        },
        ensure_ascii=False,
    )


def _format_file_list(
    files: list[Any],
    path: str,
) -> str:
    """Formate une liste de fichiers."""
    formatted_lines = [
        f"{FILE_PREFIX}{f}"
        for f in files
    ]

    formatted = "\n".join(formatted_lines)

    return json.dumps(
        {
            "success": True,
            "files": files,
            "formatted": FILES_HEADER_TEMPLATE.format(
                path=path,
                formatted=formatted,
            ),
            "count": len(files),
            "path": path,
        },
        ensure_ascii=False,
    )
