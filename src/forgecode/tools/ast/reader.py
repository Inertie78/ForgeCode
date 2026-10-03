# tools/ast/reader.py

from __future__ import annotations

import os

import aiofiles

from forgecode.core.exceptions import SandboxError
from forgecode.core.logger import LoggerManager


class AstFileReader:
    """
    Lecture asynchrone de fichiers dans la sandbox.

    Trois modes :
        1. Sans contexte (tests)     → lecture directe du chemin
        2. Avec sandbox              → sandbox.resolve() + lecture
        3. Avec workspace_root seul  → résolution manuelle + lecture

    La résolution est centralisée dans `_resolve_path()`.
    """

    def __init__(self, context=None):
        self.context = context
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    # ------------------------------------------------------------------
    # LECTURE BAS NIVEAU
    # ------------------------------------------------------------------

    async def _read_file(self, path: str) -> str:
        """Lit un fichier en UTF-8 (bas niveau)."""
        async with aiofiles.open(
            path, "r", encoding="utf-8"
        ) as f:
            return await f.read()

    # ------------------------------------------------------------------
    # RÉSOLUTION — SANDBOX
    # ------------------------------------------------------------------

    def _resolve_via_sandbox(self, path: str) -> str | None:
        """
        Résout un chemin via la sandbox si disponible.

        Returns:
            - str : chemin résolu (succès)
            - None : pas de sandbox disponible

        Raises:
            SandboxError : propagée si le chemin est invalide
        """
        if self.context is None:
            return None

        sandbox = getattr(self.context, "sandbox", None)
        if sandbox is None or not hasattr(sandbox, "resolve"):
            return None

        resolved = sandbox.resolve(path)

        self.logger.debug(
            "🔧 [FileReader] Sandbox resolved: %s -> %s",
            path,
            resolved,
        )
        return str(resolved)

    # ------------------------------------------------------------------
    # RÉSOLUTION — WORKSPACE
    # ------------------------------------------------------------------

    def _resolve_via_workspace(self, path: str) -> str | None:
        """
        Résout un chemin via workspace_root si disponible.

        Returns:
            - str : chemin résolu
            - None : pas de workspace_root
        """
        if self.context is None:
            return None

        workspace_root = getattr(self.context, "workspace_root", None)
        if workspace_root is None:
            return None

        return self._compute_workspace_path(path, workspace_root)

    def _compute_workspace_path(
        self,
        path: str,
        workspace_root: str,
    ) -> str:
        """Calcule le chemin réel sous workspace_root."""
        workspace_real = os.path.realpath(workspace_root)

        if os.path.isabs(path):
            target_real = os.path.realpath(path)
        else:
            target_real = os.path.realpath(
                os.path.join(workspace_real, path)
            )

        if not target_real.startswith(workspace_real):
            self.logger.warning(
                "⚠️ [FileReader] Path %s escapes workspace, "
                "but reading anyway",
                path,
            )

        self.logger.debug(
            "🔧 [FileReader] Workspace resolved: %s -> %s",
            path,
            target_real,
        )
        return target_real

    # ------------------------------------------------------------------
    # RÉSOLUTION — ORCHESTRATION
    # ------------------------------------------------------------------

    def _resolve_path(self, path: str) -> str:
        """
        Résout `path` selon le contexte disponible.

        Ordre de priorité :
            1. sandbox.resolve()
            2. workspace_root (avec check d'évasion)
            3. chemin absolu réel (fallback)
        """
        # 1. Sandbox
        resolved = self._resolve_via_sandbox(path)
        if resolved is not None:
            return resolved

        # 2. Workspace
        resolved = self._resolve_via_workspace(path)
        if resolved is not None:
            return resolved

        # 3. Fallback : chemin absolu réel
        return os.path.realpath(path)

    # ------------------------------------------------------------------
    # API PUBLIQUE
    # ------------------------------------------------------------------

    async def read(self, path: str) -> str:
        """
        Lit un fichier.

        - Sans contexte : lecture directe du chemin fourni.
        - Avec sandbox : résolution sécurisée puis lecture.
        - Avec workspace_root : résolution + warning si évasion.

        Raises:
            RuntimeError : si la sandbox rejette le chemin.
            FileNotFoundError : si le fichier n'existe pas.
        """
        # Mode test : pas de contexte → lecture directe
        if self.context is None:
            self.logger.debug(
                "🔧 [FileReader] No context, reading directly: %s",
                path,
            )
            return await self._read_file(path)

        # Mode sandbox : erreur fatale si sandbox refuse
        try:
            real_path = self._resolve_path(path)
        except SandboxError as exc:
            raise RuntimeError(
                f"Invalid sandbox path {path}: {exc}"
            ) from exc

        return await self._read_file(real_path)
