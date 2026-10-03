# agents/orchestrator/planner_flow/ast_detection.py

"""Détection de l'opération AST et construction du step ast_edit."""

from __future__ import annotations

import re
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# Détection de l'opération
# ---------------------------------------------------------------------------

def detect_operation_from_instructions(instruction: str) -> str | None:
    """
    Détecte l'opération AST appropriée à partir des instructions.

    Priorité :
        1. Rename (le plus spécifique)
        2. Delete
        3. Replace body
        4. Insert
        5. Par défaut : None (pas d'opération détectée)
    """
    if not isinstance(instruction, str):
        return None

    instruction_lower = instruction.lower()

    # Ordre important : du plus spécifique au plus général
    if any(kw in instruction_lower for kw in [
        "rename", "renommer", "renomme", "change name",
        "change the name", "rename function", "rename symbol",
    ]):
        return "rename_symbol"

    if any(kw in instruction_lower for kw in [
        "delete", "remove function", "supprimer",
    ]):
        return "delete_function"

    if any(kw in instruction_lower for kw in [
        "replace body", "change body", "modify body",
        "edit the function", "change the function to",
        "modifier le corps",
    ]):
        return "replace_body"

    if any(kw in instruction_lower for kw in [
        "insert", "add function", "ajouter",
    ]):
        return "insert_code"

    return None


# ---------------------------------------------------------------------------
# Construction du target par opération
# ---------------------------------------------------------------------------

def _build_rename_target(
    step: dict[str, Any],
    instruction: str,
) -> dict[str, Any]:
    """Construit le target pour rename_symbol."""
    target: dict[str, Any] = {}

    match = re.search(
        r"rename\s+(?:function\s+|symbol\s+|variable\s+)?"
        r"['\"]?(\w+)['\"]?\s+to\s+['\"]?(\w+)['\"]?",
        instruction.lower(),
    )

    if match:
        target["symbol"] = match.group(1)
        target["new_name"] = match.group(2)
    else:
        # Fallback : utiliser les champs du step s'ils existent
        target["symbol"] = step.get("old_name") or step.get("symbol")
        target["new_name"] = step.get("new_name")

    return target


def _build_delete_target(
    step: dict[str, Any],
    instruction: str,
) -> dict[str, Any]:
    """Construit le target pour delete_function."""
    target: dict[str, Any] = {}

    match = re.search(
        r"(?:delete|remove)\s+(?:function\s+)?['\"]?(\w+)['\"]?",
        instruction.lower(),
    )

    if match:
        target["function"] = match.group(1)
    else:
        target["function"] = step.get("function") or step.get("name")

    return target


def _build_replace_target(
    step: dict[str, Any],
    instruction: str,
) -> dict[str, Any]:
    """Construit le target pour replace_body."""
    target: dict[str, Any] = {}

    match = re.search(
        r"(?:function|body)\s+['\"]?(\w+)['\"]?",
        instruction.lower(),
    )

    if match:
        target["function"] = match.group(1)

    # Le nouveau body doit être dans le step
    if "new_body" in step:
        target["new_body"] = step["new_body"]
    elif "body" in step:
        target["new_body"] = step["body"]

    return target


_TARGET_BUILDERS = {
    "rename_symbol": _build_rename_target,
    "delete_function": _build_delete_target,
    "replace_body": _build_replace_target,
}


# ---------------------------------------------------------------------------
# Construction du step ast_edit
# ---------------------------------------------------------------------------

def build_ast_step_from_edit(step: dict[str, Any]) -> dict[str, Any]:
    """
    Construit un step ast_edit à partir d'un step de type "edit"
    dont les instructions contiennent une opération AST.

    Détecte automatiquement l'opération appropriée.
    """
    instruction = (
        step.get("instructions")
        or step.get("instruction")
        or ""
    )

    detected_op = detect_operation_from_instructions(instruction)

    if detected_op is None:
        return step  # Pas d'opération AST détectée

    target_builder = _TARGET_BUILDERS.get(detected_op)
    target: dict[str, Any] = {}

    if target_builder is not None:
        target = target_builder(step, instruction)

    return {
        "type": "ast_edit",
        "tool": "ast_edit",
        "path": step.get("path"),
        "language": step.get("language", "python"),
        "operation": detected_op,
        "target": target,
        "code": step.get("code"),
        "instructions": instruction,
    }


__all__ = [
    "detect_operation_from_instructions",
    "build_ast_step_from_edit",
]
