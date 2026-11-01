# tests/sandbox/test_gateway.py

"""Tests for forgecode.sandbox.gateway."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.core.exceptions import SandboxError
from forgecode.sandbox.gateway import SandboxGateway
from forgecode.sandbox.manager import SandboxManager
from forgecode.sandbox.permissions import (
    Permission,
    PermissionManager,
    PermissionPolicy,
)
from forgecode.sandbox.security_logs import SecurityLogger


@pytest.fixture
def gateway(tmp_path: Path):
    return SandboxGateway(
        sandbox=SandboxManager(str(tmp_path)),
        permissions=PermissionManager(),
    )


class TestResolveAllowed:
    def test_returns_resolved_path(self, gateway, tmp_path):
        path = gateway.resolve("workspace/foo.py", Permission.READ)
        assert path == (tmp_path / "workspace" / "foo.py").resolve()

    def test_no_exception_on_allowed(self, gateway):
        gateway.resolve("workspace/foo.py", Permission.WRITE)


class TestResolveDenied:
    def test_permission_denied_raises(self, gateway):
        # 'notes/' is outside allowed_paths but not a protected dir,
        # so SandboxManager accepts it and PermissionManager denies it.
        with pytest.raises(SandboxError, match="Permission denied"):
            gateway.resolve("notes/foo.txt", Permission.READ)

    def test_protected_dir_raises(self, gateway):
        # '.git/' is rejected by SandboxManager before permission check.
        with pytest.raises(SandboxError, match="forbidden|protected"):
            gateway.resolve(".git/config", Permission.READ)

    def test_outside_workspace_raises(self, gateway):
        with pytest.raises(SandboxError, match="Permission denied"):
            gateway.resolve("notes/foo.txt", Permission.READ)

    def test_execute_disabled_raises(self, tmp_path):
        gateway = SandboxGateway(
            sandbox=SandboxManager(str(tmp_path)),
            permissions=PermissionManager(
                PermissionPolicy(allow_execute=False)
            ),
        )
        with pytest.raises(SandboxError, match="allow_execute"):
            gateway.resolve("workspace/run.sh", Permission.EXECUTE)


class TestCheck:
    def test_check_allowed(self, gateway):
        check = gateway.check("workspace/foo.py", Permission.READ)
        assert check.allowed is True

    def test_check_denied(self, gateway):
        check = gateway.check(".git/config", Permission.READ)
        assert check.allowed is False


class TestLogging:
    def test_allowed_logged(self, tmp_path):
        logger = SecurityLogger(log_dir=tmp_path / "sec")
        gateway = SandboxGateway(
            sandbox=SandboxManager(str(tmp_path)),
            permissions=PermissionManager(),
            logger=logger,
        )
        gateway.resolve("workspace/foo.py", Permission.READ)

        records = [
            json.loads(line)
            for line in (tmp_path / "sec" / "security.log").read_text().splitlines()
            if line.strip()
        ]
        assert any(
            r["event"] == "sandbox_gateway_allowed" for r in records
        )

    def test_denied_logged(self, tmp_path):
        logger = SecurityLogger(log_dir=tmp_path / "sec")
        gateway = SandboxGateway(
            sandbox=SandboxManager(str(tmp_path)),
            permissions=PermissionManager(),
            logger=logger,
        )
        with pytest.raises(SandboxError):
            gateway.resolve(".git/config", Permission.READ)

        records = [
            json.loads(line)
            for line in (tmp_path / "sec" / "security.log").read_text().splitlines()
            if line.strip()
        ]
        assert any(
            r["event"] == "sandbox_gateway_denied" for r in records
        )
