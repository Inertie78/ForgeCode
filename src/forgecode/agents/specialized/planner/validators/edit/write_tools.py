# agents/specialized/planner/validators/edit/write_tools.py

"""Validators pour les outils d'écriture.

Outils gérés :
    - write_file                          : écrire un fichier complet
    - append_file                         : ajouter du contenu
    - edit_file                           : modifier un fichier
    - generate_patch_from_instructions    : générer un patch (legacy)
    - apply_patch                         : appliquer un patch (legacy)

Design :
    - Chaque validator retourne un step normalisé (dict).
    - Les instructions vides sont normalisées avec DEFAULT_INSTRUCTIONS.
    - Les chemins sont résolus via resolve_path() sauf pour les
      nouveaux fichiers (pas encore dans allowed_paths).
"""

from __future__ import annotations

from typing import Any

from ...constants import (
    DEFAULT_APPEND_CONTENT,
    DEFAULT_INSTRUCTIONS,
)
from ..path_resolver import resolve_path


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------


def validate_apply_patch(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step apply_patch (préserve le diff brut).

    Args:
        step: Step à valider.
        path: Chemin normalisé.

    Returns:
        Step normalisé (apply_patch ou fallback generate_patch_from_instructions).
    """
    patch = (
        step.get("patch")
        or step.get("diff")
        or step.get("content")
        or step.get("new_content")
    )

    if not patch:
        return validate_patch_instructions(step, path)

    return {
        "type": "edit",
        "tool": "apply_patch",
        "path": path,
        "patch": patch,
    }


def validate_write_file(
    step: dict[str, Any],
    path: str | None,
    allowed_paths: list[str],
    logger: Any,
    is_new_file: bool,
) -> dict[str, Any]:
    """Valide un step write_file.

    Args:
        step: Step à valider.
        path: Chemin (déjà normalisé).
        allowed_paths: Chemins autorisés (pour resolve_path).
        logger: Logger pour debug.
        is_new_file: True si le fichier n'existe pas encore.

    Returns:
        Step normalisé (write_file avec new_content).
    """
    if not is_new_file:
        path = resolve_path(path, allowed_paths, logger, "edit")

    new_content = _normalize_content(step.get("new_content"))

    return {
        "type": "edit",
        "tool": "write_file",
        "path": path,
        "new_content": new_content,
    }


def validate_edit_file(
    step: dict[str, Any],
    path: str | None,
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """Valide un step edit_file.

    Args:
        step: Step à valider.
        path: Chemin normalisé.
        allowed_paths: Chemins autorisés.
        logger: Logger pour debug.

    Returns:
        Step normalisé (edit_file avec new_content).
    """
    path = resolve_path(path, allowed_paths, logger, "edit")
    new_content = _normalize_content(step.get("new_content"))

    return {
        "type": "edit",
        "tool": "edit_file",
        "path": path,
        "new_content": new_content,
    }


def validate_append_file(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step append_file.

    Args:
        step: Step à valider.
        path: Chemin normalisé.

    Returns:
        Step normalisé (append_file avec content).
    """
    content = _extract_append_content(step)

    return {
        "type": "edit",
        "tool": "append_file",
        "path": path,
        "content": content,
    }


def validate_patch_instructions(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step generate_patch_from_instructions.

    Args:
        step: Step à valider.
        path: Chemin normalisé.

    Returns:
        Step normalisé (generate_patch_from_instructions avec instructions).
    """
    instructions = _normalize_instructions(step)

    return {
        "type": "edit",
        "tool": "generate_patch_from_instructions",
        "path": path,
        "instructions": instructions,
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _normalize_content(content: Any) -> str:
    """Normalise le contenu (new_content).

    Args:
        content: Contenu brut (str, None, ou autre).

    Returns:
        Contenu normalisé (str non-None).
    """
    if not isinstance(content, str):
        return str(content) if content is not None else ""
    return content


def _extract_append_content(step: dict[str, Any]) -> str:
    """Extrait le contenu d'append depuis plusieurs champs possibles.

    Args:
        step: Step contenant potentiellement append_content, content,
              new_content, ou instructions.

    Returns:
        Contenu extrait (ou DEFAULT_APPEND_CONTENT).
    """
    content = (
        step.get("append_content")
        or step.get("content")
        or step.get("new_content")
    )

    if not content:
        content = step.get("instructions", "")

    if not content:
        return DEFAULT_APPEND_CONTENT

    return content


def _normalize_instructions(step: dict[str, Any]) -> str:
    """Normalise les instructions (fallback DEFAULT_INSTRUCTIONS).

    Args:
        step: Step contenant potentiellement instructions/instruction.

    Returns:
        Instructions normalisées (str non-vide).
    """
    instructions = (
        step.get("instructions")
        or step.get("instruction")
        or DEFAULT_INSTRUCTIONS
    )

    if not isinstance(instructions, str):
        instructions = str(instructions)

    instructions = instructions.strip()

    if not instructions:
        return DEFAULT_INSTRUCTIONS

    return instructions
