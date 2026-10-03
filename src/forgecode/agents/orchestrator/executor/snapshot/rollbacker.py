# agents/orchestrator/executor/snapshot/rollbacker.py

"""
Restauration de l'état du workspace.

Responsabilité unique : restaurer le workspace à partir
d'un snapshot.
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

def rollback_workspace(
    snapshot: dict[str, bytes],
    ctx: Any = None,
) -> bool:
    """
    Restaure le workspace à l'état du snapshot.

    Sécurité :
        - .git est ignoré
        - les symlinks sont ignorés
        - les fichiers du snapshot doivent rester dans le workspace
        - les fichiers créés depuis le snapshot sont supprimés

    Args:
        snapshot: Snapshot à restaurer
        ctx: Contexte contenant workspace_root

    Returns:
        True si succès, False sinon
    """
    # 1. Résoudre le root
    root_path = _resolve_rollback_root(ctx)

    if root_path is None:
        return False

    # 2. Valider les chemins du snapshot
    snapshot_paths = _validate_snapshot_paths(
        snapshot,
        root_path,
    )

    # 3. Restaurer les fichiers du snapshot
    success_restore = _restore_files(
        snapshot,
        root_path,
    )

    # 4. Supprimer les fichiers créés
    success_remove = _remove_created_files(
        root_path,
        snapshot_paths,
    )

    success = success_restore and success_remove

    logger.info(
        "🔍 [EXECUTOR] Workspace rollback completed: success=%s",
        success,
    )

    return success


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _resolve_rollback_root(ctx: Any) -> Path | None:
    """
    Résout le workspace root pour le rollback.
    """
    if ctx is None:
        logger.warning(
            "⚠️ [EXECUTOR] Cannot rollback: "
            "⚠️ workspace_root unavailable"
        )
        return None

    root = getattr(ctx, "workspace_root", None)

    if not root:
        logger.warning(
            "⚠️ [EXECUTOR] Cannot rollback: "
            "⚠️ workspace_root unavailable"
        )
        return None

    try:
        root_path = Path(root).resolve()
    except (OSError, RuntimeError) as exc:
        logger.error(
            "🚨 [EXECUTOR] Cannot resolve rollback root: %s",
            exc,
        )
        return None

    if not root_path.exists():
        logger.error(
            "🚨 [EXECUTOR] Cannot rollback: "
            "🚨 workspace root does not exist: %s",
            root_path,
        )
        return None

    return root_path


def _validate_snapshot_paths(
    snapshot: dict[str, bytes],
    root_path: Path,
) -> set[str]:
    """
    Valide que tous les chemins du snapshot sont dans le workspace.

    Returns:
        Set des chemins valides
    """
    snapshot_paths: set[str] = set()

    for filename in snapshot:
        try:
            path = Path(filename).resolve()
            path.relative_to(root_path)
            snapshot_paths.add(str(path))
        except (OSError, RuntimeError, ValueError):
            logger.error(
                "🚨 [EXECUTOR] Invalid snapshot path ignored: %s",
                filename,
            )

    return snapshot_paths


def _restore_files(
    snapshot: dict[str, bytes],
    root_path: Path,
) -> bool:
    """
    Restaure les fichiers du snapshot.

    Returns:
        True si tous les fichiers ont été restaurés
    """
    success = True

    for filename, content in snapshot.items():
        try:
            path = Path(filename).resolve()

            # Vérifier que le chemin est dans le workspace
            relative = path.relative_to(root_path)

            # Ignorer .git
            if GIT_DIR_NAME in relative.parts:
                continue

            # Créer les dossiers parents si nécessaire
            path.parent.mkdir(parents=True, exist_ok=True)

            # Écrire le contenu
            path.write_bytes(content)

        except (OSError, RuntimeError, ValueError) as exc:
            logger.error(
                "🚨 [EXECUTOR] Rollback failed for %s: %s",
                filename,
                exc,
            )
            success = False

    return success


def _remove_created_files(
    root_path: Path,
    snapshot_paths: set[str],
) -> bool:
    """
    Supprime les fichiers créés depuis le snapshot.

    Returns:
        True si tous les fichiers ont été supprimés
    """
    success = True

    for path in root_path.rglob("*"):
        if not _should_remove_file(path, root_path, snapshot_paths):
            continue

        try:
            path.unlink()
            logger.debug(
                "🔧 [EXECUTOR] Removed created file: %s",
                path,
            )
        except (OSError, RuntimeError, ValueError) as exc:
            logger.error(
                "🚨 [EXECUTOR] Could not remove created file %s: %s",
                path,
                exc,
            )
            success = False

    return success


def _should_remove_file(
    path: Path,
    root_path: Path,
    snapshot_paths: set[str],
) -> bool:
    """
    Détermine si un fichier doit être supprimé.
    """
    try:
        if path.is_symlink():
            return False

        if not path.is_file():
            return False

        relative = path.relative_to(root_path)

        if GIT_DIR_NAME in relative.parts:
            return False

        resolved = str(path.resolve())

        if resolved in snapshot_paths:
            return False

        return True

    except (OSError, RuntimeError, ValueError):
        return False
