# tests/agents/orchestrator/patch_pipeline/test_backup.py

from pathlib import Path

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils
from forgecode.agents.orchestrator.patch_pipeline.backup import backup_file, rollback

from .conftest import FakeBackupManager


class TestBackupFile:
    def test_success(self, workspace: Path):
        target = workspace / "target.py"
        bm = FakeBackupManager()
        meta = meta_utils.new_meta()

        assert backup_file(bm, str(target), meta) is True
        assert meta["backup_path"]
        assert "Backup created" in meta["timeline"]

    def test_missing_backup_method(self, workspace: Path):
        target = workspace / "target.py"
        bm = object()  # no backup method
        meta = meta_utils.new_meta()

        assert backup_file(bm, str(target), meta) is False
        assert "Backup failed" in meta["timeline"]
        assert meta["last_error"]

    def test_backup_raises(self, workspace: Path):
        target = workspace / "target.py"
        bm = FakeBackupManager(fail=True)
        meta = meta_utils.new_meta()

        assert backup_file(bm, str(target), meta) is False
        assert meta["last_error"]


class TestRollback:
    def test_success(self, workspace: Path):
        target = workspace / "target.py"
        bm = FakeBackupManager()
        bm.backup(str(target))

        # Modifier le fichier
        target.write_text("MODIFIED")

        meta = meta_utils.new_meta()
        assert rollback(bm, meta) is True
        assert meta["rollback_success"] is True
        assert target.read_text() == "print('hello')\n"
        assert "Rollback executed" in meta["timeline"]

    def test_missing_restore_method(self):
        bm = object()
        meta = meta_utils.new_meta()

        assert rollback(bm, meta) is False
        assert meta["rollback_success"] is False
        assert "Rollback failed" in meta["timeline"]

    def test_restore_raises(self):
        bm = FakeBackupManager(fail=True)
        meta = meta_utils.new_meta()

        assert rollback(bm, meta) is False
        assert meta["rollback_success"] is False
