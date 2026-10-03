# agents/orchestrator/executor/snapshot/snapshotter.py

"""
Capture de l'état du workspace.

Responsabilité unique : créer un snapshot en mémoire
de tous les fichiers du workspace.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

GIT_DIR_NAME: str = ".git"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def snapshot_workspace(
    ctx: Any,
) -> dict[str, bytes]:
    """
    Capture l'état des fichiers du workspace.

    Les symlinks et .git sont ignorés.

    Le snapshot représente l'état propre initial utilisé
    pour les rollbacks successifs.

    Args:
        ctx: Contexte contenant workspace_root

    Returns:
        Dict {chemin_absolu: contenu_bytes}
        Vide si erreur
    """
    # 1. Résoudre le root
    root_path = _resolve_workspace_root(ctx)

    if root_path is None:
        return {}

    # 2. Parcourir les fichiers
    snapshot = _collect_files(root_path)

    logger.debug(
        "🔧 [EXECUTOR] Workspace snapshot created: %d files",
        len(snapshot),
    )

    return snapshot


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _resolve_workspace_root(ctx: Any) -> Path | None:
    """
    Résout le workspace root.

    Returns:
        Le Path résolu, ou None si erreur
    """
    root = getattr(ctx, "workspace_root", None)

    if not root:
        logger.warning(
            "⚠️ [EXECUTOR] Cannot snapshot workspace: "
            "⚠️ workspace_root unavailable"
        )
        return None

    try:
        root_path = Path(root).resolve()
    except (OSError, RuntimeError) as exc:
        logger.error(
            "🚨 [EXECUTOR] Cannot resolve workspace root %r: %s",
            root,
            exc,
        )
        return None

    if not root_path.exists():
        logger.warning(
            "⚠️ [EXECUTOR] Workspace root does not exist: %s",
            root_path,
        )
        return None

    if not root_path.is_dir():
        logger.error(
            "🚨 [EXECUTOR] workspace_root is not a directory: %s",
            root_path,
        )
        return None

    return root_path


def _collect_files(
    root_path: Path,
) -> dict[str, bytes]:
    """
    Collecte tous les fichiers du workspace.

    Ignore :
        - symlinks
        - répertoire .git
        - non-fichiers
    """
    snapshot: dict[str, bytes] = {}

    for path in root_path.rglob("*"):
        if not _should_include_file(path, root_path):
            continue

        try:
            resolved = str(path.resolve())
            snapshot[resolved] = path.read_bytes()
        except (OSError, ValueError, RuntimeError) as exc:
            logger.warning(
                "⚠️ [EXECUTOR] Could not snapshot %s: %s",
                path,
                exc,
            )

    return snapshot


def _should_include_file(
    path: Path,
    root_path: Path,
) -> bool:
    """
    Détermine si un fichier doit être inclus dans le snapshot.
    """
    try:
        if path.is_symlink():
            return False

        if not path.is_file():
            return False

        relative = path.relative_to(root_path)

        if GIT_DIR_NAME in relative.parts:
            return False

        return True

    except (OSError, ValueError, RuntimeError):
        return False
