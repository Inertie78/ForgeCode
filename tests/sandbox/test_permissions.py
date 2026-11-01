# tests/sandbox/test_permissions.py

"""Tests for forgecode.sandbox.permissions."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from forgecode.sandbox.permissions import (
    Permission,
    PermissionCheck,
    PermissionManager,
    PermissionPolicy,
)


# ---------------------------------------------------------------------------
# Default policy behaviour
# ---------------------------------------------------------------------------
class TestDefaultPolicy:
    """Default policy: workspace/ allowed, denied dirs blocked."""

    def test_read_in_workspace_allowed(self) -> None:
        mgr = PermissionManager()
        result = mgr.check("workspace/foo.py", Permission.READ)
        assert result.allowed is True
        assert "READ allowed" in result.reason

    def test_write_in_workspace_allowed(self) -> None:
        mgr = PermissionManager()
        assert mgr.is_allowed("workspace/foo.py", Permission.WRITE) is True

    def test_outside_workspace_denied(self) -> None:
        mgr = PermissionManager()
        result = mgr.check("notes/foo.txt", Permission.READ)
        assert result.allowed is False
        assert "not in allowed_paths" in result.reason

    def test_git_config_denied(self) -> None:
        mgr = PermissionManager()
        result = mgr.check(".git/config", Permission.READ)
        assert result.allowed is False
        assert "denied_paths" in result.reason

    def test_env_file_denied(self) -> None:
        mgr = PermissionManager()
        assert mgr.is_allowed(".env", Permission.READ) is False

    def test_config_dir_denied(self) -> None:
        mgr = PermissionManager()
        assert mgr.is_allowed("config/settings.toml", Permission.WRITE) is False

    def test_configuration_prefix_not_falsely_denied(self) -> None:
        """A path like 'configuration/' must NOT match denied 'config'."""
        mgr = PermissionManager()
        # 'configuration' is neither allowed nor denied by default,
        # so it falls through to the whitelist check and is denied
        # for a *different* reason than 'denied_paths'.
        result = mgr.check("configuration/foo.py", Permission.READ)
        assert result.allowed is False
        assert "denied_paths" not in result.reason
        assert "not in allowed_paths" in result.reason


# ---------------------------------------------------------------------------
# Configurable policy
# ---------------------------------------------------------------------------
class TestConfigurablePolicy:
    """Policy is fully configurable via PermissionPolicy."""

    def test_allow_execute_false(self) -> None:
        policy = PermissionPolicy(allow_execute=False)
        mgr = PermissionManager(policy)
        result = mgr.check("workspace/run.sh", Permission.EXECUTE)
        assert result.allowed is False
        assert "allow_execute=False" in result.reason

    def test_allow_delete_false(self) -> None:
        policy = PermissionPolicy(allow_delete=False)
        mgr = PermissionManager(policy)
        result = mgr.check("workspace/foo.py", Permission.DELETE)
        assert result.allowed is False
        assert "allow_delete=False" in result.reason

    def test_custom_allowed_paths(self) -> None:
        policy = PermissionPolicy(allowed_paths=("workspace", "tests"))
        mgr = PermissionManager(policy)
        assert mgr.is_allowed("tests/test_foo.py", Permission.READ) is True
        assert mgr.is_allowed("workspace/foo.py", Permission.READ) is True

    def test_denied_wins_over_allowed(self) -> None:
        policy = PermissionPolicy(
            allowed_paths=("workspace", "config"),
            denied_paths=("config",),
        )
        mgr = PermissionManager(policy)
        assert mgr.is_allowed("config/foo.py", Permission.READ) is False


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------
class TestEdgeCases:
    def test_empty_path_denied(self) -> None:
        mgr = PermissionManager()
        result = mgr.check("", Permission.READ)
        assert result.allowed is False
        assert "Empty" in result.reason

    def test_absolute_path_denied(self) -> None:
        mgr = PermissionManager()
        result = mgr.check("/etc/passwd", Permission.READ)
        assert result.allowed is False
        assert "Absolute" in result.reason

    def test_windows_absolute_path_denied(self) -> None:
        mgr = PermissionManager()
        result = mgr.check("C:/Windows/foo", Permission.READ)
        assert result.allowed is False
        assert "Absolute" in result.reason


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------
class TestImmutability:
    def test_permission_check_frozen(self) -> None:
        check = PermissionCheck(allowed=True, reason="ok")
        with pytest.raises(FrozenInstanceError):
            check.allowed = False  # type: ignore[misc]

    def test_permission_policy_frozen(self) -> None:
        policy = PermissionPolicy()
        with pytest.raises(FrozenInstanceError):
            policy.allow_execute = False  # type: ignore[misc]

    def test_default_policy_values(self) -> None:
        policy = PermissionPolicy()
        assert policy.allowed_paths == ("workspace",)
        assert policy.denied_paths == ("config", ".git", ".env")
        assert policy.allow_execute is True
        assert policy.allow_delete is True
