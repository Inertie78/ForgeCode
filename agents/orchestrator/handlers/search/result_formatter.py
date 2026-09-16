# agents/orchestrator/handlers/search/result_formatter.py

"""
Formatage du résultat de recherche en JSON.

Responsabilité unique : transformer un résultat brut
en réponse JSON structurée.
"""

from __future__ import annotations

import json
from typing import Any

from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_search_result(
    result: Any,
    args: dict[str, Any],
) -> str:
    """
    Formate le résultat de recherche en JSON.

    Gère tous les cas :
        - Exception
        - Résultat legacy (dict sans 'success')
        - Échec (success=False)
        - Succès (liste vide ou remplie)

    Args:
        result: Résultat brut du tool
        args: Arguments de la recherche

    Returns:
        Chaîne JSON formatée
    """
    path = args["path"]
    query = args["query"]

    # Cas 1 : Exception
    if isinstance(result, Exception):
        return build_error_json(
            str(result),
            path=path,
            query=query,
        )

    # Cas 2 : Legacy (pas d'attribut success)
    if not hasattr(result, "success"):
        return _format_legacy(result, path, query)

    # Cas 3 : Échec
    if not result.success:
        return build_error_json(
            result.error,
            path=path,
            query=query,
        )

    # Cas 4 : Succès
    return _format_success(result.output, path, query)


# ---------------------------------------------------------------------------
# FORMATTERS
# ---------------------------------------------------------------------------

def _format_legacy(
    result: Any,
    path: str,
    query: str,
) -> str:
    """
    Formate un résultat legacy (dict sans 'success').

    Normalise le résultat en liste de matches :
        - Si c'est un dict avec une clé 'matches', extrait la liste
        - Si c'est une liste, l'utilise directement
        - Sinon, l'utilise tel quel
    """
    matches = _extract_matches(result)

    return json.dumps(
        {
            "success": True,
            "matches": matches,
            "path": path,
            "query": query,
        },
        ensure_ascii=False,
    )


def _extract_matches(result: Any) -> Any:
    """
    Extrait la liste de matches d'un résultat legacy.

    Si le résultat est un dict contenant une clé 'matches',
    la valeur de cette clé est retournée (normalisation).

    Sinon, le résultat est retourné tel quel.
    """
    if isinstance(result, dict) and "matches" in result:
        return result["matches"]

    return result


def _format_success(
    output: Any,
    path: str,
    query: str,
) -> str:
    """Formate un résultat de succès."""
    # Cas 4a : Output n'est pas une liste
    if not isinstance(output, list):
        return _format_non_list(output, path, query)

    # Cas 4b : Liste vide
    if not output:
        return _format_empty(path, query)

    # Cas 4c : Liste remplie
    return _format_matches(output, path, query)


def _format_non_list(
    output: Any,
    path: str,
    query: str,
) -> str:
    """Formate un output non-liste."""
    return json.dumps(
        {
            "success": True,
            "matches": output,
            "path": path,
            "query": query,
        },
        ensure_ascii=False,
    )


def _format_empty(
    path: str,
    query: str,
) -> str:
    """Formate un résultat vide."""
    return json.dumps(
        {
            "success": True,
            "matches": [],
            "formatted": f"No matches found for '{query}' in {path}",
            "count": 0,
            "path": path,
            "query": query,
        },
        ensure_ascii=False,
    )


def _format_matches(
    matches: list[dict[str, Any]],
    path: str,
    query: str,
) -> str:
    """Formate une liste de matches."""
    formatted_lines = [
        _format_single_match(match)
        for match in matches
    ]

    formatted = "\n".join(formatted_lines)

    return json.dumps(
        {
            "success": True,
            "matches": matches,
            "formatted": f"Matches for '{query}' in {path}:\n{formatted}",
            "count": len(matches),
            "path": path,
            "query": query,
        },
        ensure_ascii=False,
    )


def _format_single_match(match: dict[str, Any]) -> str:
    """Formate un match individuel."""
    file = match.get("file", "")
    line = match.get("line", "")
    content = match.get("content", "")

    return f"  📄 {file}:{line}: {content}"
