# sandbox/permissions.py

"""Declarative permission manager for ForgeCode sandbox.

Complements :class:`SandboxManager` (path resolution) with an
explicit, I/O-free permission policy layer:

- :class:`Permission`           — READ / WRITE / EXECUTE / DELETE
- :class:`PermissionPolicy`     — frozen, configurable policy
- :class:`PermissionCheck`      — frozen result (allowed + reason)
- :class:`PermissionManager`    — pure decision, no side effects

This module performs no filesystem access and no logging.
Security logging is delegated to :mod:`forgecode.sandbox.security_logs`
(introduced in the next chantier).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class Permission(Enum):
    """Operations that can be checked against a policy."""

    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    DELETE = "delete"


@dataclass(frozen=True)
class PermissionPolicy:
    """Declarative policy for permission checks.

    Attributes:
        allowed_paths: Whitelist of top-level path segments allowed
            inside the sandbox. A path is allowed iff its first
            segment is in this tuple.
        denied_paths: Blacklist of top-level path segments denied
            unconditionally. Takes precedence over ``allowed_paths``.
        allow_execute: If False, EXECUTE is always denied.
        allow_delete: If False, DELETE is always denied.
    """

    allowed_paths: tuple[str, ...] = ("workspace",)
    denied_paths: tuple[str, ...] = ("config", ".git", ".env")
    allow_execute: bool = True
    allow_delete: bool = True


@dataclass(frozen=True)
class PermissionCheck:
    """Outcome of a permission check.

    Attributes:
        allowed: Whether the operation is permitted.
        reason: Human-readable explanation. Always populated,
            on success or failure.
    """

    allowed: bool
    reason: str


class PermissionManager:
    """Pure, declarative permission checker.

    ``PermissionManager`` does not touch the filesystem. Paths are
    interpreted as sandbox-relative (e.g. ``"workspace/foo.py"``).
    Absolute paths are rejected: they must be normalized upstream
    by :class:`SandboxManager`.
    """

    def __init__(self, policy: PermissionPolicy | None = None) -> None:
        self._policy = policy or PermissionPolicy()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check(self, path: str, permission: Permission) -> PermissionCheck:
        """Check ``path`` against the policy for ``permission``.

        Evaluation order (first match wins):

        1. Empty path -> denied.
        2. Absolute path -> denied (must be normalized upstream).
        3. First segment in ``denied_paths`` -> denied.
        4. First segment not in ``allowed_paths`` -> denied.
        5. ``EXECUTE`` with ``allow_execute=False`` -> denied.
        6. ``DELETE`` with ``allow_delete=False`` -> denied.
        7. Otherwise -> allowed.
        """
        pre = self._check_preconditions(path)
        if pre is not None:
            return pre

        segment = self._check_path_segment(path)
        if segment is not None:
            return segment

        flag = self._check_operation_flag(permission)
        if flag is not None:
            return flag

        return PermissionCheck(
            True,
            f"{permission.value.upper()} allowed on '{path}'",
        )

    def is_allowed(self, path: str, permission: Permission) -> bool:
        """Convenience shortcut around :meth:`check`."""
        return self.check(path, permission).allowed

    # ------------------------------------------------------------------
    # Internal steps
    # ------------------------------------------------------------------

    @staticmethod
    def _check_preconditions(path: str) -> PermissionCheck | None:
        """Reject empty or absolute paths. Return None if OK."""
        if not path:
            return PermissionCheck(False, "Empty path")

        raw = path.lstrip("/\\")
        if not raw:
            return PermissionCheck(
                False, "Empty path after stripping separators",
            )

        # Reject absolute paths (POSIX or Windows style).
        if Path(path).is_absolute() or (
            len(path) >= 2 and path[1] == ":" and path[0].isalpha()
        ):
            return PermissionCheck(
                False,
                f"Absolute path not allowed in declarative policy: {path!r}",
            )

        return None

    def _check_path_segment(self, path: str) -> PermissionCheck | None:
        """Check the first path segment against denied/allowed lists."""
        raw = path.lstrip("/\\")
        parts = Path(raw).parts
        if not parts:
            return PermissionCheck(False, f"Invalid path: {path!r}")

        first = parts[0]

        # Denied paths take precedence.
        if first in self._policy.denied_paths:
            return PermissionCheck(
                False,
                f"Path '{first}' is in denied_paths",
            )

        # Whitelist.
        if first not in self._policy.allowed_paths:
            return PermissionCheck(
                False,
                f"Path '{first}' is not in allowed_paths "
                f"({self._policy.allowed_paths})",
            )

        return None

    def _check_operation_flag(
        self,
        permission: Permission,
    ) -> PermissionCheck | None:
        """Check operation-specific policy flags."""
        if permission is Permission.EXECUTE and not self._policy.allow_execute:
            return PermissionCheck(
                False,
                "EXECUTE denied by policy (allow_execute=False)",
            )
        if permission is Permission.DELETE and not self._policy.allow_delete:
            return PermissionCheck(
                False,
                "DELETE denied by policy (allow_delete=False)",
            )
        return None
