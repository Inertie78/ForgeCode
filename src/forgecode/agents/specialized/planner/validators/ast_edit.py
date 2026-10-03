# agents/specialized/planner/validators/ast_edit.py

"""
Validator pour les steps AST edit.

Responsabilité unique : normaliser un step de type 'ast_edit'.

Découpage :
    - _extract_path              : extraction + normalisation du path
    - _normalize_path_from_test  : décode les chemins de test
    - _normalize_language        : normalise le langage
    - _normalize_operation       : normalise l'opération
    - _normalize_target          : normalise la cible
    - _normalize_replace_body    : cas spécifique replace_body
"""

from __future__ import annotations

import re
from typing import Any

from ..constants import (
    DEFAULT_LANGUAGE,
    DEFAULT_OPERATION,
)
from .path_resolver import resolve_path


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

# Pattern pour extraire le nom de fichier depuis un chemin de test
_TEST_PATH_PATTERN: str = r"\d+/[^/]+/([^/]+\.py)$"

# Suffixe à retirer du chemin
_SAMPLE_SUFFIX: str = "/sample.py"
_SAMPLE_REPLACEMENT: str = "sample.py"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_ast_edit(
    step: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """
    Normalise un step AST edit.

    Args:
        step: Step à normaliser
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug

    Returns:
        Step AST edit normalisé
    """
    path = _extract_path(step, allowed_paths, logger)
    language = _normalize_language(step.get("language"))
    operation = _normalize_operation(step.get("operation"))
    target = _normalize_target(step.get("target"), operation)

    return {
        "type": "ast_edit",
        "tool": "ast_edit",
        "path": path,
        "language": language,
        "operation": operation,
        "target": target,
    }


# ---------------------------------------------------------------------------
# HELPERS - PATH
# ---------------------------------------------------------------------------

def _extract_path(
    step: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> Any:
    """Extrait et normalise le path."""
    path = step.get("path")

    if not path or not isinstance(path, str):
        return resolve_path(path, allowed_paths, logger, "ast_edit")

    # Décoder les chemins de test
    decoded = _normalize_path_from_test(path, logger)

    if decoded != path:
        path = decoded

    # Résoudre avec allowed_paths
    return resolve_path(path, allowed_paths, logger, "ast_edit")


def _normalize_path_from_test(
    path: str,
    logger: Any,
) -> str:
    """
    Décode les chemins de test en nom de fichier simple.

    Exemples :
        "123/test_abc/sample.py" → "sample.py"
        "/tmp/xyz/sample.py"     → "sample.py"
    """
    # Cas 1 : pattern numérique de test
    match = re.search(_TEST_PATH_PATTERN, path)

    if match:
        filename = match.group(1)
        logger.debug(
            "🔧 [VALIDATE_PLAN] Extracted filename "
            "from test path: %s",
            filename,
        )
        return filename

    # Cas 2 : chemin contenant /sample.py
    if _SAMPLE_SUFFIX in path:
        logger.debug(
            "🔧 [VALIDATE_PLAN] Normalized path to: %s",
            _SAMPLE_REPLACEMENT,
        )
        return _SAMPLE_REPLACEMENT

    return path


# ---------------------------------------------------------------------------
# HELPERS - LANGUAGE
# ---------------------------------------------------------------------------

def _normalize_language(language: Any) -> str:
    """Normalise le langage."""
    if not isinstance(language, str) or not language.strip():
        return DEFAULT_LANGUAGE

    return language


# ---------------------------------------------------------------------------
# HELPERS - OPERATION
# ---------------------------------------------------------------------------

def _normalize_operation(operation: Any) -> str:
    """Normalise l'opération."""
    if not isinstance(operation, str) or not operation.strip():
        return DEFAULT_OPERATION

    return operation


# ---------------------------------------------------------------------------
# HELPERS - TARGET
# ---------------------------------------------------------------------------

def _normalize_target(
    target: Any,
    operation: str,
) -> dict[str, Any]:
    """
    Normalise la cible de l'opération.

    Args:
        target: Cible brute
        operation: Opération (pour cas spécifique)

    Returns:
        Cible normalisée (toujours un dict)
    """
    target = _ensure_dict(target)

    if operation == "replace_body":
        _normalize_replace_body(target)

    return target


def _ensure_dict(target: Any) -> dict[str, Any]:
    """S'assure que la cible est un dict."""
    if target is None:
        return {}

    if not isinstance(target, dict):
        return {"value": target}

    return target


def _normalize_replace_body(
    target: dict[str, Any],
) -> None:
    """
    Normalise les clés spécifiques à replace_body.

    Effectue les renommages :
        - "name" → "function"
        - "body" → "new_body"
        - "code" → "new_body"
    """
    if "function" not in target and "name" in target:
        target["function"] = target.pop("name")

    if "new_body" not in target:
        if "body" in target:
            target["new_body"] = target.pop("body")
        elif "code" in target:
            target["new_body"] = target.pop("code")
