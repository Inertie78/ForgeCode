# agents/orchestrator/patch_store.py

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

from forgecode.core.logger import LoggerManager


PATCH_FILE_NAME = ".forgecode_patch.json"


class PatchStore:
    """
    Stockage persistant du dernier patch généré.

    Responsabilités :
        - garder en mémoire le dernier patch
        - persister sur disque (workspace/.forgecode_patch.json)
        - vérifier l'existence d'un patch pour un chemin
        - effacer le patch courant
    """

    def __init__(self, workspace_root: str | Path) -> None:
        self._logger = LoggerManager.get_logger(self.__class__.__name__)
        self._workspace_root = Path(workspace_root)
        self._last_patch: Optional[dict[str, Any]] = None

    # ------------------------------------------------------------------
    # CHEMIN
    # ------------------------------------------------------------------

    @property
    def patch_file_path(self) -> Path:
        return self._workspace_root / PATCH_FILE_NAME

    # ------------------------------------------------------------------
    # ÉCRITURE
    # ------------------------------------------------------------------

    def set(self, patch: dict[str, Any]) -> None:
        """Stocke le patch en mémoire et sur disque."""
        self._last_patch = patch

        try:
            patch_file = self.patch_file_path
            with open(patch_file, "w", encoding="utf-8") as f:
                json.dump(patch, f, indent=2)

            self._logger.debug(
                "🔧 [PatchStore] Persisted patch to %s",
                patch_file,
            )
        except OSError as exc:
            self._logger.warning(
                "⚠️ [PatchStore] Failed to persist patch: %s",
                exc,
            )

    # ------------------------------------------------------------------
    # LECTURE
    # ------------------------------------------------------------------

    def get(self) -> Optional[dict[str, Any]]:
        """Récupère le patch (mémoire puis disque)."""
        if self._last_patch is not None:
            return self._last_patch

        try:
            patch_file = self.patch_file_path
            if patch_file.exists():
                with open(patch_file, "r", encoding="utf-8") as f:
                    patch = json.load(f)

                self._last_patch = patch
                self._logger.debug(
                    "🔧 [PatchStore] Loaded patch from %s",
                    patch_file,
                )
                return patch
        except (OSError, json.JSONDecodeError) as exc:
            self._logger.warning(
                "⚠️ [PatchStore] Failed to load patch: %s",
                exc,
            )

        return None

    def has_patch_for(self, path: str) -> bool:
        """Vérifie si un patch existe pour un chemin donné."""
        patch = self.get()
        if patch is None:
            return False

        stored_path = patch.get("path")
        if stored_path is None:
            return False

        return self._paths_match(str(stored_path), str(path))

    # ------------------------------------------------------------------
    # SUPPRESSION
    # ------------------------------------------------------------------

    def clear(self) -> None:
        """Efface le patch (mémoire + disque)."""
        self._last_patch = None

        try:
            patch_file = self.patch_file_path
            if patch_file.exists():
                patch_file.unlink()

            self._logger.debug("🔧 [PatchStore] Cleared stored patch")
        except OSError as exc:
            self._logger.warning(
                "⚠️ [PatchStore] Failed to clear patch: %s",
                exc,
            )

    # ------------------------------------------------------------------
    # MATCHING (privé)
    # ------------------------------------------------------------------

    def _paths_match(self, stored: str, given: str) -> bool:
        """
        Compare deux chemins selon 3 stratégies :
            1. comparaison exacte
            2. comparaison par nom de fichier
            3. comparaison par suffixe
        """
        stored_norm = os.path.normpath(stored)
        given_norm = os.path.normpath(given)

        if stored_norm == given_norm:
            self._logger.debug(
                "🔧 [PatchStore] exact match for %s", given_norm
            )
            return True

        stored_name = Path(stored_norm).name
        given_name = Path(given_norm).name

        if stored_name == given_name:
            self._logger.debug(
                "🔧 [PatchStore] name match for %s", given_norm
            )
            return True

        if (
            stored_norm.endswith(given_norm)
            or given_norm.endswith(stored_norm)
        ):
            self._logger.debug(
                "🔧 [PatchStore] endswith match for %s", given_norm
            )
            return True

        self._logger.debug(
            "🔧 [PatchStore] no match for %s", given_norm
        )
        return False
