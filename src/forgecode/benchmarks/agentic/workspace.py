# benchmarks/agentic/workspace.py

"""
Gestion du workspace pour le mode orch.

L'AgentOrchestrator écrit dans `workspace/` (racine du projet). En mode
benchmark, on ne veut pas polluer ce dossier ni être influencé par les
fichiers existants.

WorkspaceManager :
    - backup le contenu de workspace/ dans un dossier temporaire
    - vide workspace/
    - à la sortie : restore le contenu d'origine

Usage :
    with WorkspaceManager(Path("workspace")):
        # workspace/ est vide
        result = await run_workflow_orch(orch, task)
    # workspace/ est restauré
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from types import TracebackType
from typing import Optional


# ---------------------------------------------------------------------------
# WORKSPACE MANAGER
# ---------------------------------------------------------------------------


class WorkspaceManager:
    """
    Backup/vide/restore un répertoire workspace.

    Utilisé comme context manager :
        with WorkspaceManager(Path("workspace")):
            ...
    """

    def __init__(
        self,
        workspace: Path,
        *,
        keep_backup: bool = False,
    ) -> None:
        """
        Args:
            workspace   : chemin du répertoire à gérer
            keep_backup : si True, garde le backup après restore
                          (utile pour debug)
        """
        self.workspace = Path(workspace)
        self.keep_backup = keep_backup
        self._backup_dir: Optional[Path] = None

    def __enter__(self) -> "WorkspaceManager":
        self.backup()
        self.clear()
        return self

    def __exit__( # noqa: ARG002 — protocole context manager
        self,
        exc_type: Optional[type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> None:
        self.restore()
        self.cleanup_backup()

    # ------------------------------------------------------------------
    # OPÉRATIONS
    # ------------------------------------------------------------------

    def backup(self) -> Optional[Path]:
        """
        Backup le contenu actuel du workspace.

        Returns:
            Le chemin du backup, ou None si le workspace n'existait pas.
        """
        if not self.workspace.exists():
            return None

        backup_dir = Path(tempfile.mkdtemp(prefix="forgecode_ws_bak_"))
        # Copier le contenu
        for item in self.workspace.iterdir():
            target = backup_dir / item.name
            if item.is_dir():
                shutil.copytree(item, target, symlinks=True)
            else:
                shutil.copy2(item, target)

        self._backup_dir = backup_dir
        return backup_dir

    def clear(self) -> None:
        """Vide le workspace (crée le dossier s'il n'existe pas)."""
        if self.workspace.exists():
            shutil.rmtree(self.workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)

    def restore(self) -> None:
        """Restaure le contenu du backup dans le workspace."""
        if self._backup_dir is None:
            return

        if self.workspace.exists():
            shutil.rmtree(self.workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)

        for item in self._backup_dir.iterdir():
            target = self.workspace / item.name
            if item.is_dir():
                shutil.copytree(item, target, symlinks=True)
            else:
                shutil.copy2(item, target)

    def cleanup_backup(self) -> None:
        """
        Supprime le backup temporaire.

        Ne fait rien si keep_backup=True (le backup est conservé pour
        debug/audit).
        """
        if self.keep_backup:
            return
        if self._backup_dir is not None and self._backup_dir.exists():
            shutil.rmtree(self._backup_dir, ignore_errors=True)
            self._backup_dir = None

    def list_files(self) -> list[Path]:
        """Liste les fichiers actuellement dans le workspace."""
        if not self.workspace.exists():
            return []
        return sorted(self.workspace.rglob("*"))


__all__ = ["WorkspaceManager"]
