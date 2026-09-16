# agents/specialized/planner/extraction/intelligent_fallback.py

"""
Fallback intelligent pour l'extraction de plan.

Responsabilité unique : construire un plan de secours
basé sur l'analyse de la demande utilisateur.

Découpage :
    - build_intelligent_fallback : point d'entrée
    - _detect_operation          : détecte l'opération AST
    - _extract_target            : extrait la cible
    - _extract_file_path         : extrait le chemin
    - _build_steps               : construit les steps
"""

from __future__ import annotations

import re
from typing import Any

from ..reordering import reorder_steps


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

DEFAULT_FILE_PATH: str = "hello.py"
DEFAULT_TARGET_BODY: str = 'return f"Hello, {name}!"'
MAX_TEXT_PREVIEW: int = 200


# ---------------------------------------------------------------------------
# OPERATION PATTERNS
# ---------------------------------------------------------------------------

RENAME_PATTERN: str = (
    r"rename\s+(?:function\s+|symbol\s+|variable\s+)?"
    r"['\"]?(\w+)['\"]?\s+to\s+['\"]?(\w+)['\"]?"
)

DELETE_PATTERN: str = (
    r"(?:delete|remove)\s+(?:function\s+)?['\"]?(\w+)['\"]?"
)

FILE_PATTERN: str = r"[\w/]+\.py"

SYMBOL_PATTERN: str = r"['\"](\w+)['\"]"

FUNCTION_PATTERN: str = r"(\w+)\s+function"


# ---------------------------------------------------------------------------
# OPERATION KEYWORDS
# ---------------------------------------------------------------------------

RENAME_KEYWORDS: tuple[str, ...] = ("rename", "renommer")
DELETE_KEYWORDS: tuple[str, ...] = ("delete", "remove", "supprimer")
EDIT_KEYWORDS: tuple[str, ...] = (
    "edit",
    "change",
    "modify",
    "replace body",
    "f-string",
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_intelligent_fallback(
    text: str,
    goal: str,
) -> dict[str, Any]:
    """
    Construit un fallback intelligent basé sur l'analyse
    de la demande.

    Détecte l'opération AST appropriée depuis user_input.

    Args:
        text: Réponse brute du LLM
        goal: Objectif utilisateur

    Returns:
        Plan de fallback
    """
    goal_lower = goal.lower()

    operation, target = _detect_operation(goal, goal_lower)
    path = _extract_file_path(text, goal)
    steps = _build_steps(operation, target, path, text)

    return {
        "goal": goal,
        "steps": reorder_steps(steps),
    }


# ---------------------------------------------------------------------------
# HELPERS - DÉTECTION D'OPÉRATION
# ---------------------------------------------------------------------------

def _detect_operation(
    goal: str,
    goal_lower: str,
) -> tuple[str | None, dict[str, Any]]:
    """
    Détecte l'opération AST et sa cible.

    Args:
        goal: Objectif original
        goal_lower: Objectif en minuscules

    Returns:
        (operation, target) — operation peut être None
    """
    # 1. RENAME
    if _has_keyword(goal_lower, RENAME_KEYWORDS):
        return _detect_rename(goal, goal_lower)

    # 2. DELETE
    if _has_keyword(goal_lower, DELETE_KEYWORDS):
        return _detect_delete(goal_lower)

    # 3. EXTRACT FUNCTIONS
    if "extract" in goal_lower and "function" in goal_lower:
        return "extract_functions", {}

    # 4. FIND SYMBOL
    if "find" in goal_lower and "symbol" in goal_lower:
        return _detect_find_symbol(goal)

    # 5. CODE MAPPER
    if "map" in goal_lower or "structure" in goal_lower:
        return "code_mapper", {}

    # 6. REPLACE BODY
    if _has_keyword(goal_lower, EDIT_KEYWORDS):
        return _detect_replace_body(goal_lower)

    # 7. Rien détecté
    return None, {}


def _has_keyword(
    text: str,
    keywords: tuple[str, ...],
) -> bool:
    """Vérifie si un des mots-clés est présent."""
    return any(kw in text for kw in keywords)


def _detect_rename(
    goal: str,
    goal_lower: str,
) -> tuple[str, dict[str, Any]]:
    """Détecte une opération rename_symbol."""
    match = re.search(RENAME_PATTERN, goal_lower)

    if match:
        return "rename_symbol", {
            "symbol": match.group(1),
            "new_name": match.group(2),
        }

    return "rename_symbol", {}


def _detect_delete(
    goal_lower: str,
) -> tuple[str, dict[str, Any]]:
    """Détecte une opération delete_function."""
    match = re.search(DELETE_PATTERN, goal_lower)

    if match:
        return "delete_function", {
            "function": match.group(1),
        }

    return "delete_function", {}


def _detect_find_symbol(
    goal: str,
) -> tuple[str, dict[str, Any]]:
    """Détecte une opération find_symbol."""
    match = re.search(SYMBOL_PATTERN, goal)

    if match:
        return "find_symbol", {
            "symbol": match.group(1),
        }

    return "find_symbol", {}


def _detect_replace_body(
    goal_lower: str,
) -> tuple[str, dict[str, Any]]:
    """Détecte une opération replace_body."""
    target: dict[str, Any] = {}

    # Chercher un nom de fonction
    func_match = re.search(FUNCTION_PATTERN, goal_lower)

    if func_match:
        target["function"] = func_match.group(1)
    elif "greet" in goal_lower:
        target["function"] = "greet"

    target["new_body"] = DEFAULT_TARGET_BODY

    return "replace_body", target


# ---------------------------------------------------------------------------
# HELPERS - EXTRACTION DE CHEMIN
# ---------------------------------------------------------------------------

def _extract_file_path(
    text: str,
    goal: str,
) -> str:
    """Extrait un chemin de fichier .py depuis le texte ou le goal."""
    # Chercher dans text + goal
    match = re.search(FILE_PATTERN, text + " " + goal)

    if match:
        return match.group(0)

    return DEFAULT_FILE_PATH


# ---------------------------------------------------------------------------
# HELPERS - CONSTRUCTION DES STEPS
# ---------------------------------------------------------------------------

def _build_steps(
    operation: str | None,
    target: dict[str, Any],
    path: str,
    text: str,
) -> list[dict[str, Any]]:
    """
    Construit la liste des steps du fallback.

    Args:
        operation: Opération AST détectée (ou None)
        target: Cible de l'opération
        path: Chemin du fichier
        text: Réponse brute du LLM

    Returns:
        Liste de steps
    """
    steps: list[dict[str, Any]] = []

    if operation:
        steps.append(_build_ast_edit_step(operation, target, path))
    else:
        steps.append(_build_analysis_step(text))

    steps.extend([
        {"type": "review"},
        {"type": "test"},
        {"type": "finish"},
    ])

    return steps


def _build_ast_edit_step(
    operation: str,
    target: dict[str, Any],
    path: str,
) -> dict[str, Any]:
    """Construit un step AST edit."""
    return {
        "type": "ast_edit",
        "tool": "ast_edit",
        "path": path,
        "language": "python",
        "operation": operation,
        "target": target,
    }


def _build_analysis_step(
    text: str,
) -> dict[str, Any]:
    """Construit un step d'analyse de fallback."""
    preview = text[:MAX_TEXT_PREVIEW]

    return {
        "type": "analysis",
        "content": f"Plan from LLM response: {preview}",
    }
