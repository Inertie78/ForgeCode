# tests/sandbox/test_security_logs.py

"""Tests for forgecode.sandbox.security_logs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.sandbox.permissions import (
    Permission,
    PermissionCheck,
    PermissionManager,
    PermissionPolicy,
)
from forgecode.sandbox.security_logs import (
    ReasonCode,
    SecurityEvent,
    SecurityLogger,
    hash_path,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
@pytest.fixture
def log_dir(tmp_path: Path) -> Path:
    return tmp_path / "security"


def _read_lines(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


# ---------------------------------------------------------------------------
# hash_path
# ---------------------------------------------------------------------------
class TestHashPath:
    def test_hash_is_deterministic(self) -> None:
        assert hash_path("/etc/passwd") == hash_path("/etc/passwd")

    def test_hash_is_short(self) -> None:
        assert len(hash_path("/any/path")) == 16

    def test_hash_differs_for_different_paths(self) -> None:
        assert hash_path("/a") != hash_path("/b")


# ---------------------------------------------------------------------------
# log_permission_check
# ---------------------------------------------------------------------------
class TestLogPermissionCheck:
    def test_writes_one_json_line(self, log_dir: Path) -> None:
        logger = SecurityLogger(log_dir=log_dir)
        mgr = PermissionManager()

        check = mgr.check("workspace/foo.py", Permission.READ)
        logger.log_permission_check(check, "workspace/foo.py", Permission.READ)

        lines = _read_lines(log_dir / "security.log")
        assert len(lines) == 1
        record = lines[0]
        assert record["event"] == "permission_check"
        assert record["allowed"] is True
        assert record["permission"] == "read"
        assert record["reason"] == ReasonCode.ALLOWED
        assert record["path_hash"] == hash_path("workspace/foo.py")
        assert "path" not in record  # raw path never persisted
        assert "ts" in record

    def test_denied_write(self, log_dir: Path) -> None:
        logger = SecurityLogger(log_dir=log_dir)
        mgr = PermissionManager()

        check = mgr.check(".git/config", Permission.READ)
        logger.log_permission_check(check, ".git/config", Permission.READ)

        record = _read_lines(log_dir / "security.log")[0]
        assert record["allowed"] is False
        assert record["reason"] == ReasonCode.DENIED_PATH


# ---------------------------------------------------------------------------
# log_blocked_command
# ---------------------------------------------------------------------------
class TestLogBlockedCommand:
    def test_writes_command_hash_not_raw(self, log_dir: Path) -> None:
        logger = SecurityLogger(log_dir=log_dir)
        logger.log_blocked_command("rm -rf /", "forbidden token: rm -rf")

        record = _read_lines(log_dir / "security.log")[0]
        assert record["event"] == "command_blocked"
        assert record["allowed"] is False
        assert record["reason"] == ReasonCode.COMMAND_FORBIDDEN
        assert record["command_hash"] == hash_path("rm -rf /")
        assert "command" not in record  # raw command never persisted


# ---------------------------------------------------------------------------
# log_path_rejected
# ---------------------------------------------------------------------------
class TestLogPathRejected:
    def test_writes_path_hash(self, log_dir: Path) -> None:
        logger = SecurityLogger(log_dir=log_dir)
        logger.log_path_rejected("../etc/passwd", ReasonCode.PATH_TRAVERSAL)

        record = _read_lines(log_dir / "security.log")[0]
        assert record["event"] == "path_rejected"
        assert record["allowed"] is False
        assert record["reason"] == ReasonCode.PATH_TRAVERSAL
        assert record["path_hash"] == hash_path("../etc/passwd")
        assert "path" not in record


# ---------------------------------------------------------------------------
# Rotation config
# ---------------------------------------------------------------------------
class TestRotation:
    def test_file_created_on_first_emit(self, log_dir: Path) -> None:
        # delay=True → file not created until first log
        SecurityLogger(log_dir=log_dir)
        assert not (log_dir / "security.log").exists()

        SecurityLogger(log_dir=log_dir).log(
            SecurityEvent.PERMISSION_CHECK,
            allowed=True,
            reason=ReasonCode.ALLOWED,
        )
        assert (log_dir / "security.log").exists()


# ---------------------------------------------------------------------------
# Robustness
# ---------------------------------------------------------------------------
class TestRobustness:
    def test_does_not_raise_on_unwritable_dir(self, tmp_path: Path) -> None:
        # Use a path that exists as a FILE, so mkdir will fail
        blocker = tmp_path / "not_a_dir"
        blocker.write_text("x")

        logger = SecurityLogger(log_dir=blocker)  # must not raise
        logger.log(
            SecurityEvent.PERMISSION_CHECK,
            allowed=True,
            reason=ReasonCode.ALLOWED,
        )

    def test_no_raw_path_ever_logged(self, log_dir: Path) -> None:
        logger = SecurityLogger(log_dir=log_dir)
        secret_path = "/home/user/.ssh/id_rsa"
        logger.log(
            SecurityEvent.PATH_REJECTED,
            path=secret_path,
            allowed=False,
            reason=ReasonCode.PROTECTED_DIR,
        )

        content = (log_dir / "security.log").read_text(encoding="utf-8")
        assert secret_path not in content
        assert "id_rsa" not in content
        assert ".ssh" not in content
        assert hash_path(secret_path) in content


# ---------------------------------------------------------------------------
# End-to-end with PermissionManager
# ---------------------------------------------------------------------------
class TestEndToEnd:
    def test_allow_then_deny_trail(self, log_dir: Path) -> None:
        logger = SecurityLogger(log_dir=log_dir)
        policy = PermissionPolicy(allow_execute=False)
        mgr = PermissionManager(policy)

        check_ok = mgr.check("workspace/run.sh", Permission.READ)
        logger.log_permission_check(check_ok, "workspace/run.sh", Permission.READ)

        check_ko = mgr.check("workspace/run.sh", Permission.EXECUTE)
        logger.log_permission_check(check_ko, "workspace/run.sh", Permission.EXECUTE)

        records = _read_lines(log_dir / "security.log")
        assert len(records) == 2
        assert records[0]["allowed"] is True
        assert records[1]["allowed"] is False
        assert records[1]["reason"] == ReasonCode.EXECUTE_DISABLED
