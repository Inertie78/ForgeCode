# agents/orchestrator/backup_manager.py

from __future__ import annotations

import os
import shutil
import tempfile

from typing import Dict
from types import TracebackType

from forgecode.core.logger import LoggerManager


logger = LoggerManager.get_logger(__name__)


class FileBackupManager:
    """
    Gestionnaire de sauvegardes de fichiers.

    Chaque fichier original est sauvegardé une seule fois.
    Les sauvegardes sont conservées dans un répertoire temporaire
    jusqu'à la fin du cycle de traitement.

    Contrat :

        backup(path) -> str | None
        restore_all() -> bool
        has_backup(path) -> bool
    """

    def __init__(
        self,
        prefix: str = "forgecode_backup_",
    ) -> None:

        # === DEBUG ===
        logger.debug(f"🔧 os.getcwd() = {os.getcwd()}")
        logger.debug(f"🔧 tempfile.tempdir = {tempfile.tempdir}")
        logger.debug(f"🔧 os.environ.get('TMPDIR') = {os.environ.get('TMPDIR')}")

        # === FORCER LE RÉPERTOIRE TEMPORAIRE ===
        # La seule façon fiable est d'utiliser dir='/tmp/' explicitement
        self.root = tempfile.mkdtemp(
            prefix=prefix,
            dir='/tmp/'  # ← FORCER
        )

        # Vérifier où le dossier a été créé
        logger.debug(f"🔧 self.root = {self.root}")

        # Si le dossier est créé dans le projet, on le déplace ou on supprime
        if self.root.startswith(os.getcwd()):
            logger.warning(f"⚠️ WARNING: Backup created in project directory: {self.root}")

        self.backups: Dict[str, str] = {}

        logger.debug(
            "🔧 [BackupManager] Created backup root at %s",
            self.root,
        )

    # ---------------------------------------------------------
    # PATH
    # ---------------------------------------------------------

    @staticmethod
    def _normalize_path(
        path: str,
    ) -> str:
        """
        Normalise un chemin afin que les recherches dans `backups`
        soient cohérentes.
        """

        return os.path.abspath(
            os.path.normpath(path)
        )

    def _safe_backup_path(
        self,
        path: str,
    ) -> str:
        """
        Génère un nom de backup unique.

        Deux fichiers portant le même basename peuvent donc être
        sauvegardés sans collision.
        """

        filename = os.path.basename(path)

        unique_name = (
            f"{filename}_{len(self.backups)}"
        )

        return os.path.join(
            self.root,
            unique_name,
        )

    # ---------------------------------------------------------
    # BACKUP
    # ---------------------------------------------------------

    def backup(
        self,
        path: str,
    ) -> str | None:
        """
        Sauvegarde un fichier.

        Retourne le chemin du backup créé.

        Retourne le backup existant si le fichier a déjà été
        sauvegardé.

        Retourne None en cas d'échec.
        """

        normalized_path = self._normalize_path(
            path
        )

        if normalized_path in self.backups:
            logger.debug(
                "🔧 [BackupManager] Backup already exists for %s",
                normalized_path,
            )

            return self.backups[
                normalized_path
            ]

        if not os.path.exists(
            normalized_path
        ):
            logger.error(
                "🚨 [BackupManager] Cannot backup missing file: %s",
                normalized_path,
            )

            return None

        if not os.path.isfile(
            normalized_path
        ):
            logger.error(
                "🚨 [BackupManager] Path is not a file: %s",
                normalized_path,
            )

            return None

        try:
            backup_path = self._safe_backup_path(
                normalized_path
            )

            shutil.copy2(
                normalized_path,
                backup_path,
            )

            self.backups[
                normalized_path
            ] = backup_path

            logger.info(
                "🔍 [BackupManager] Backup created: %s -> %s",
                normalized_path,
                backup_path,
            )

            return backup_path

        except OSError as exc:
            logger.error(
                "🚨 [BackupManager] Failed to backup %s: %s",
                normalized_path,
                exc,
            )

            return None

    # ---------------------------------------------------------
    # RESTORE
    # ---------------------------------------------------------

    def restore_all(
        self,
    ) -> bool:
        """
        Restaure tous les fichiers sauvegardés.

        Continue la restauration même si un fichier échoue.

        Retourne :

            True  -> toutes les restaurations ont réussi
            False -> au moins une restauration a échoué
        """

        logger.warning(
            "⚠️ [BackupManager] Restoring all backups"
        )

        success = True

        for (
            original_path,
            backup_path,
        ) in list(
            self.backups.items()
        ):
            try:
                if not os.path.exists(
                    backup_path
                ):
                    logger.error(
                        "🚨 [BackupManager] Missing backup file: %s",
                        backup_path,
                    )

                    success = False
                    continue

                original_parent = os.path.dirname(
                    original_path
                )

                if original_parent:
                    os.makedirs(
                        original_parent,
                        exist_ok=True,
                    )

                shutil.copy2(
                    backup_path,
                    original_path,
                )

                logger.debug(
                    "🔧 [BackupManager] Restored %s from %s",
                    original_path,
                    backup_path,
                )

            except OSError as exc:
                logger.error(
                    "🚨 [BackupManager] Failed to restore %s: %s",
                    original_path,
                    exc,
                )

                success = False

        return success

    # ---------------------------------------------------------
    # QUERY
    # ---------------------------------------------------------

    def has_backup(
        self,
        path: str,
    ) -> bool:
        """
        Indique si un backup existe pour le fichier.
        """

        normalized_path = self._normalize_path(
            path
        )

        return normalized_path in self.backups

    def get_backup_path(
        self,
        path: str,
    ) -> str | None:
        """
        Retourne le chemin du backup associé à un fichier.
        """

        normalized_path = self._normalize_path(
            path
        )

        return self.backups.get(
            normalized_path
        )

    # ---------------------------------------------------------
    # CLEANUP
    # ---------------------------------------------------------

    def cleanup(
        self,
    ) -> None:
        """
        Supprime le répertoire temporaire de backups.
        """

        if not self.root:
            return

        try:
            shutil.rmtree(
                self.root,
                ignore_errors=True,
            )

            logger.debug(
                "🔧 [BackupManager] Backup root removed: %s",
                self.root,
            )

        except OSError as exc:
            logger.warning(
                "⚠️ [BackupManager] Failed to cleanup %s: %s",
                self.root,
                exc,
            )

    def __enter__(
        self,
    ) -> FileBackupManager:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.cleanup()
