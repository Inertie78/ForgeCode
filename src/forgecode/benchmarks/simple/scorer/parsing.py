# benchmarks/simple/scorer/parsing.py

"""Parsing JSON tolérant + extraction de fonctions AST."""

from __future__ import annotations

import ast
import json
from typing import Any, Optional


def _strip_markdown_fences(text: str) -> str:
    """Retire les fences markdown ```json ... ``` ou ``` ... ```."""
    candidate = text.strip()
    if candidate.startswith("```json"):
        candidate = candidate[len("```json"):]
    elif candidate.startswith("```"):
        candidate = candidate[len("```"):]
    if candidate.endswith("```"):
        candidate = candidate[: -len("```")]
    return candidate.strip()


def _try_load_json(text: str) -> Optional[dict[str, Any]]:
    """Tente json.loads, retourne None si échec ou si non-dict."""
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _extract_balanced_json(text: str) -> Optional[dict[str, Any]]:
    """Extrait le premier objet {...} englobant et tente de le parser."""
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return _try_load_json(text[start : end + 1])


def _try_parse_json(text: str) -> Optional[dict[str, Any]]:
    """
    Tente de parser un JSON depuis un texte LLM.

    Gère :
        - JSON pur
        - JSON entouré de ```json ... ```
        - JSON entouré de ``` ... ```
        - JSON avec du texte avant/après

    Retourne None si aucun JSON valide n'est trouvé.
    """
    if not isinstance(text, str):
        return None

    candidate = _strip_markdown_fences(text)

    # Tentative directe
    parsed = _try_load_json(candidate)
    if parsed is not None:
        return parsed

    # Extraction du premier objet JSON équilibré
    return _extract_balanced_json(candidate)


def _extract_function(
    tree: ast.Module, name: str
) -> Optional[ast.FunctionDef]:
    """Trouve la FunctionDef de nom `name` dans l'AST."""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None
