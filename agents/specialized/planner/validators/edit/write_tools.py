# agents/specialized/planner/validators/edit/write_tools.py

"""
Validators pour les outils d'écriture.

Outils :
    - write_file
    - append_file
    - generate_patch_from_instructions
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
    """Valide un step apply_patch (préserve le diff brut)."""
    patch = (
        step.get("patch")
        or step.get("diff")
        or step.get("content")
        or step.get("new_content")
    )

    if not patch:
        # Pas de diff fourni : on retombe sur la génération par instructions
        # ET on transmet le user_input original si disponible, sinon
        # on laisse _normalize_instructions gérer le défaut.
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
    """
    Valide un step write_file.

    Args:
        step: Step à valider
        path: Chemin (déjà normalisé)
        allowed_paths: Chemins autorisés
        logger: Logger
        is_new_file: True si c'est un nouveau fichier

    Returns:
        Step normalisé
    """
    # Résoudre le path SEULEMENT si ce n'est pas un nouveau fichier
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
    """Valide un step edit_file."""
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
    """Valide un step append_file."""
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
    """Valide un step generate_patch_from_instructions."""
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
    """Normalise le contenu (new_content)."""
    if not isinstance(content, str):
        return str(content) if content is not None else ""

    return content


def _extract_append_content(step: dict[str, Any]) -> str:
    """Extrait le contenu d'append."""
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
    """Normalise les instructions."""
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
