# agents/orchestrator/executor/review/patch_recovery.py

"""
Récupération de patch pour le reviewer.

Responsabilité unique : tenter de générer un patch
depuis le workspace quand le reviewer rejette à cause
de l'absence de patch.
"""

from __future__ import annotations

import os
from typing import Any

from forgecode.core.logger import LoggerManager


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

PYTHON_EXTENSION: str = ".py"

NO_CHANGE_KEYWORDS: tuple[str, ...] = (
    "no code",
    "no changes",
    "patch does not contain",
    "no modifications",
    "no patch",
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def is_no_change_rejection(
    issues: list[Any],
) -> bool:
    """
    Détermine si le reviewer a rejeté pour cause d'absence
    de modifications.

    Args:
        issues: Liste des problèmes signalés par le reviewer

    Returns:
        True si c'est un rejet pour "no changes"
    """
    if not issues:
        return False

    issues_str = [str(i).lower() for i in issues]

    for issue in issues_str:
        for keyword in NO_CHANGE_KEYWORDS:
            if keyword in issue:
                return True

    return False


def ensure_patch_from_workspace(
    ctx: Any,
    file_path: str,
) -> bool:
    """
    Lit un fichier depuis le workspace et le stocke comme patch.

    Args:
        ctx: Contexte de l'agent
        file_path: Chemin relatif du fichier

    Returns:
        True si le patch a été généré avec succès
    """
    if not _has_metadata(ctx):
        ctx.metadata = {}

    if _has_existing_patch(ctx):
        return True

    full_path = _resolve_full_path(ctx, file_path)

    if full_path is None:
        return False

    if not os.path.exists(full_path):
        logger.debug(
            "🔧 [EXECUTOR] File does not exist: %s",
            file_path,
        )
        return False

    content = _read_file(full_path)

    if content is None:
        return False

    _store_patch(ctx, file_path, content)

    logger.info(
        "🔍 [EXECUTOR] Generated patch from workspace for: %s",
        file_path,
    )

    return True


def find_most_recent_python_file(
    ctx: Any,
) -> str | None:
    """
    Scanne le workspace pour trouver le fichier Python
    le plus récent.

    Args:
        ctx: Contexte de l'agent

    Returns:
        Chemin relatif du fichier le plus récent, ou None
    """
    try:
        workspace_root = getattr(ctx, "workspace_root", ".")

        python_files = _collect_python_files(workspace_root)

        if not python_files:
            return None

        python_files.sort(key=lambda x: x[1], reverse=True)

        file_path = os.path.relpath(
            python_files[0][0],
            workspace_root,
        )

        logger.debug(
            "🔧 [EXECUTOR] Found most recent Python file: %s",
            file_path,
        )

        return file_path

    except Exception as exc:
        logger.debug(
            "🔧 [EXECUTOR] Could not scan workspace: %s",
            exc,
        )
        return None


def find_last_write_file(ctx: Any) -> str | None:
    """
    Récupère le dernier fichier écrit depuis le contexte.

    Ordre de résolution :
        1. ctx.metadata["last_write_file"]["path"]
        2. ctx.last_step["path"]
        3. ctx.metadata["patch"]["path"]
    """
    return (
        _from_last_write_file(ctx)
        or _from_last_step(ctx)
        or _from_existing_patch(ctx)
    )


def should_auto_approve_write_file(ctx: Any) -> bool:
    """
    Détermine si on doit auto-approuver un write_file.

    Les write_file créent du nouveau contenu, donc
    ils peuvent être auto-approuvés après génération
    du patch.
    """
    last_step = getattr(ctx, "last_step", None)

    if not isinstance(last_step, dict):
        return False

    return last_step.get("tool") == "write_file"


# ---------------------------------------------------------------------------
# HELPERS - FILE RESOLUTION
# ---------------------------------------------------------------------------

def _from_last_write_file(ctx: Any) -> str | None:
    """Extrait le path depuis ctx.metadata['last_write_file']."""
    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return None

    last_write = metadata.get("last_write_file")

    if not isinstance(last_write, dict):
        return None

    return last_write.get("path")


def _from_last_step(ctx: Any) -> str | None:
    """Extrait le path depuis ctx.last_step."""
    last_step = getattr(ctx, "last_step", None)

    if not isinstance(last_step, dict):
        return None

    return last_step.get("path")


def _from_existing_patch(ctx: Any) -> str | None:
    """Extrait le path depuis ctx.metadata['patch']."""
    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return None

    patch = metadata.get("patch")

    if not isinstance(patch, dict):
        return None

    return patch.get("path")


# ---------------------------------------------------------------------------
# HELPERS - METADATA
# ---------------------------------------------------------------------------

def _has_metadata(ctx: Any) -> bool:
    """Vérifie que ctx a un attribut metadata."""
    return (
        hasattr(ctx, "metadata")
        and ctx.metadata is not None
    )


def _has_existing_patch(ctx: Any) -> bool:
    """Vérifie si un patch existe déjà."""
    if not isinstance(ctx.metadata, dict):
        return False

    return bool(
        ctx.metadata.get("patch")
        or ctx.metadata.get("patch_diff")
    )


def _resolve_full_path(
    ctx: Any,
    file_path: str,
) -> str | None:
    """Résout le chemin complet du fichier."""
    try:
        workspace_root = getattr(ctx, "workspace_root", ".")
        return os.path.join(workspace_root, file_path)
    except Exception:
        return None


def _read_file(full_path: str) -> str | None:
    """Lit le contenu d'un fichier."""
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.debug(
            "🔧 [EXECUTOR] Could not read file for patch: %s",
            e,
        )
        return None


def _store_patch(
    ctx: Any,
    file_path: str,
    content: str,
) -> None:
    """Stocke le patch dans ctx.metadata."""
    ctx.metadata["patch"] = {
        "path": file_path,
        "new_content": content,
        "type": "read_from_workspace",
    }

    ctx.metadata["patch_diff"] = (
        f"File: {file_path}\n"
        f"Content length: {len(content)} chars"
    )


def _collect_python_files(
    workspace_root: str,
) -> list[tuple[str, float]]:
    """Collecte tous les fichiers Python du workspace."""
    python_files = []

    for root, _, files in os.walk(workspace_root):
        for file in files:
            if file.endswith(PYTHON_EXTENSION):
                path = os.path.join(root, file)
                mtime = os.path.getmtime(path)
                python_files.append((path, mtime))

    return python_files
