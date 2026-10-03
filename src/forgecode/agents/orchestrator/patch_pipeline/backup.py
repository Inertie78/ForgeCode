# agents/orchestrator/patch_pipeline/backup.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager

from . import meta as meta_utils

logger = LoggerManager.get_logger(__name__)


def backup_file(
    backup_manager: Any,
    path: str,
    meta: dict[str, Any],
) -> bool:
    """
    Crée une sauvegarde du fichier avant modification.
    Retourne True si la sauvegarde a réussi.
    """
    try:
        resolved_path = str(Path(path).resolve())

        backup = getattr(backup_manager, "backup", None)
        if not callable(backup):
            raise AttributeError(
                "FileBackupManager.backup() is not available"
            )

        backup_path = backup(resolved_path)

        meta_utils.record(meta, "Backup created")
        meta["backup_path"] = (
            str(backup_path) if backup_path is not None else ""
        )

        logger.info(
            "🔍 [PatchPipeline] Backup created: %s",
            resolved_path,
        )
        return True

    except Exception as exc:
        logger.exception(
            "💥 [PatchPipeline] Backup failed for %s: %s",
            path,
            exc,
        )
        meta_utils.set_error(meta, str(exc), "Backup failed")
        return False


def rollback(backup_manager: Any, meta: dict[str, Any]) -> bool:
    """
    Restaure les fichiers depuis les backups.
    Retourne True si le rollback a réussi.
    """
    try:
        restore_all = getattr(backup_manager, "restore_all", None)
        if not callable(restore_all):
            raise AttributeError(
                "FileBackupManager.restore_all() is not available"
            )

        restore_all()

        meta["rollback_success"] = True
        meta_utils.record(meta, "Rollback executed")

        logger.info("🔍 [PatchPipeline] Rollback executed")
        return True

    except Exception as exc:
        meta["rollback_success"] = False
        meta["rollback_error"] = str(exc)
        meta_utils.record(meta, "Rollback failed")

        logger.exception(
            "💥 [PatchPipeline] Rollback failed: %s",
            exc,
        )
        return False
