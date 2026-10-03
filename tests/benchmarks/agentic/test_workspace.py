# tests/benchmarks/agentic/test_workspace.py

"""Tests de benchmarks.agentic.workspace."""

from __future__ import annotations

from pathlib import Path

from forgecode.benchmarks.agentic.workspace import WorkspaceManager


class TestWorkspaceManager:
    def test_empty_workspace(self, tmp_path: Path):
        workspace = tmp_path / "workspace"
        # Le dossier n'existe pas encore
        with WorkspaceManager(workspace):
            assert workspace.exists()
            assert list(workspace.iterdir()) == []
        # Restore ne crée rien si le workspace n'existait pas
        # Mais ici on a créé le dossier, on le laisse exister vide
        assert workspace.exists()

    def test_backup_and_restore(self, tmp_path: Path):
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        (workspace / "hello.py").write_text("print('hello')", encoding="utf-8")
        (workspace / "sub").mkdir()
        (workspace / "sub" / "nested.py").write_text("x = 1", encoding="utf-8")

        with WorkspaceManager(workspace):
            # Workspace est vidé
            assert list(workspace.iterdir()) == []
            # On écrit un fichier temporaire
            (workspace / "temp.py").write_text("temp", encoding="utf-8")

        # Workspace est restauré (hello.py, sub/)
        files = sorted(p.name for p in workspace.iterdir())
        assert "hello.py" in files
        assert "sub" in files
        assert "temp.py" not in files

    def test_clear_on_enter(self, tmp_path: Path):
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        (workspace / "existing.py").write_text("x", encoding="utf-8")

        manager = WorkspaceManager(workspace)
        manager.backup()
        manager.clear()

        assert list(workspace.iterdir()) == []

    def test_cleanup_backup(self, tmp_path: Path):
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        (workspace / "f.py").write_text("x", encoding="utf-8")

        manager = WorkspaceManager(workspace)
        backup = manager.backup()
        assert backup is not None
        assert backup.exists()

        manager.restore()
        manager.cleanup_backup()
        assert not backup.exists()

    def test_keep_backup(self, tmp_path: Path):
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        (workspace / "f.py").write_text("x", encoding="utf-8")

        manager = WorkspaceManager(workspace, keep_backup=True)
        backup = manager.backup()
        assert backup is not None

        manager.restore()
        # Cleanup ne supprime PAS si keep_backup
        manager.cleanup_backup()
        assert backup.exists()

        # Nettoyage manuel pour ne pas polluer /tmp
        import shutil
        shutil.rmtree(backup, ignore_errors=True)

    def test_nested_workspace(self, tmp_path: Path):
        workspace = tmp_path / "deep" / "workspace"
        workspace.mkdir(parents=True)
        (workspace / "a.py").write_text("x", encoding="utf-8")
        (workspace / "b").mkdir()
        (workspace / "b" / "c.py").write_text("y", encoding="utf-8")

        with WorkspaceManager(workspace):
            assert list(workspace.iterdir()) == []

        # Restore complet
        assert (workspace / "a.py").exists()
        assert (workspace / "b" / "c.py").exists()
