# agents/orchestrator/handlers/ast_edit/args_extractor.py

"""
Extraction et normalisation des arguments AST_EDIT.

Responsabilité unique : transformer un step en arguments
typés et normalisés (nettoyage du path inclus).
"""

from __future__ import annotations

from typing import Any, TypedDict

from .constants import (
    DEFAULT_LANGUAGE,
    DEFAULT_OPERATION,
    WORKSPACE_PREFIX,
)


# ---------------------------------------------------------------------------
# TYPES
# ---------------------------------------------------------------------------

class AstEditArgs(TypedDict):
    """Arguments typés pour ast_edit."""
    path: str
    language: str
    operation: str
    target: dict[str, Any]


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def extract_ast_edit_args(
    step: dict[str, Any],
) -> AstEditArgs | None:
    """
    Extrait et normalise les arguments d'un step AST_EDIT.

    Args:
        step: Step brut

    Returns:
        AstEditArgs si valide, None si path manquant

    Examples:
        >>> extract_ast_edit_args({"path": "hello.py"})
        {'path': 'hello.py', 'language': 'python', 'operation': '', 'target': {}}

        >>> extract_ast_edit_args({"path": "workspace/hello.py"})
        {'path': 'hello.py', ...}

        >>> extract_ast_edit_args({})
        None
    """
    path = step.get("path")

    if not path or not isinstance(path, str):
        return None

    return {
        "path": _normalize_path(path),
        "language": step.get("language", DEFAULT_LANGUAGE),
        "operation": step.get("operation", DEFAULT_OPERATION),
        "target": _extract_target(step),
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _normalize_path(path: str) -> str:
    """
    Normalise le path en retirant le préfixe 'workspace/'.

    Examples:
        >>> _normalize_path("workspace/hello.py")
        'hello.py'

        >>> _normalize_path("hello.py")
        'hello.py'
    """
    if path.startswith(WORKSPACE_PREFIX):
        return path[len(WORKSPACE_PREFIX):]

    return path


def _extract_target(
    step: dict[str, Any],
) -> dict[str, Any]:
    """Extrait le target (garantit un dict)."""
    target = step.get("target", {})

    if not isinstance(target, dict):
        return {}

    return target
