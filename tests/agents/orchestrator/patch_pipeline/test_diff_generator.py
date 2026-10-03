# tests/agents/orchestrator/patch_pipeline/test_diff_generator.py

from pathlib import Path

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils
from forgecode.agents.orchestrator.patch_pipeline.diff_generator import generate_diff

from .conftest import FakeBackupManager


class TestGenerateDiffHappyPath:
    def test_generates_diff(self, workspace: Path):
        target = workspace / "target.py"
        bm = FakeBackupManager()
        bm.backup(str(target))

        # Modifier le fichier
        target.write_text("print('modified')\n")

        meta = meta_utils.new_meta()
        generate_diff(bm, str(target), meta)

        assert meta["patch_diff"]
        assert "modified" in meta["patch_diff"]
        assert "Diff generated" in meta["timeline"]


class TestGenerateDiffErrors:
    def test_no_backup_registered(self, workspace: Path):
        target = workspace / "target.py"
        bm = FakeBackupManager()
        meta = meta_utils.new_meta()

        generate_diff(bm, str(target), meta)
        assert "diff error" in meta["patch_diff"]
        assert "Diff error" in meta["timeline"]

    def test_backup_file_missing(self, workspace: Path):
        target = workspace / "target.py"
        bm = FakeBackupManager()
        bm.backup(str(target))
        # Supprimer le backup
        bm.backups[str(target)].unlink()

        meta = meta_utils.new_meta()
        generate_diff(bm, str(target), meta)
        assert "diff error" in meta["patch_diff"]

    def test_patched_file_missing(self, workspace: Path):
        target = workspace / "target.py"
        bm = FakeBackupManager()
        bm.backup(str(target))
        target.unlink()  # supprimer le fichier patché

        meta = meta_utils.new_meta()
        generate_diff(bm, str(target), meta)
        assert "diff error" in meta["patch_diff"]
