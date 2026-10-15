# tests/agents/test_backup_manager.py
from forgecode.agents.orchestrator.backup_manager import FileBackupManager


def test_backup_and_restore(tmp_path):
    file = tmp_path / "test.txt"
    file.write_text("hello")

    bm = FileBackupManager()
    bm.backup(str(file))

    file.write_text("modified")
    assert file.read_text() == "modified"

    bm.restore_all()
    assert file.read_text() == "hello"


def test_backup_idempotent(tmp_path):
    file = tmp_path / "test.txt"
    file.write_text("hello")

    bm = FileBackupManager()
    p1 = bm.backup(str(file))
    p2 = bm.backup(str(file))

    assert p1 == p2
    assert bm.has_backup(str(file))
