# sandbox/gateway.py

"""Single entry point for all sandbox-mediated operations.

:class:`SandboxGateway` composes the three security layers:

1. :class:`SandboxManager`    — path integrity (traversal, absolute, protected)
2. :class:`PermissionManager` — declarative policy (read/write/execute/delete)
3. :class:`SecurityLogger`    — audit trail (JSON lines, hashed paths)

The gateway is the recommended entry point for tools that need to:

- Resolve a user-provided path safely
- Check that an operation is permitted
- Log the decision for audit

Each step is still available individually (for advanced use cases),
but the gateway chains them in the correct order and fails safely.
"""

from __future__ import annotations

from pathlib import Path

from forgecode.core.exceptions import SandboxError
from forgecode.sandbox.manager import SandboxManager
from forgecode.sandbox.permissions import (
    Permission,
    PermissionCheck,
    PermissionManager,
)
from forgecode.sandbox.security_logs import (
    ReasonCode,
    SecurityEvent,
    SecurityLogger,
)


class SandboxGateway:
    """Orchestrates resolve -> check -> log.

    Args:
        sandbox: Path resolution manager.
        permissions: Declarative permission checker.
        logger: Optional security logger (audit trail).
    """

    def __init__(
        self,
        sandbox: SandboxManager,
        permissions: PermissionManager,
        logger: SecurityLogger | None = None,
    ) -> None:
        self._sandbox = sandbox
        self._permissions = permissions
        self._logger = logger

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def resolve(self, path: str, permission: Permission) -> Path:
        """Resolve ``path`` and check ``permission``.

        Returns the resolved absolute path on success.

        Raises:
            SandboxError: if path resolution or permission fails.
        """
        try:
            resolved = self._sandbox.resolve(path)
        except SandboxError as exc:
            # Path integrity failed before permission check:
            # log the rejection, then re-raise.
            self._log_denied_raw(path, permission, str(exc))
            raise

        check = self._permissions.check(path, permission)
        if not check.allowed:
            self._log_denied(path, permission, check)
            raise SandboxError(
                f"Permission denied for {permission.value} on {path!r}: "
                f"{check.reason}"
            )

        self._log_allowed(path, permission)
        return resolved

    def check(self, path: str, permission: Permission) -> PermissionCheck:
        """Check ``permission`` on ``path`` without resolving it.

        Convenience wrapper that logs the decision.
        """
        check = self._permissions.check(path, permission)
        if check.allowed:
            self._log_allowed(path, permission)
        else:
            self._log_denied(path, permission, check)
        return check

    # ------------------------------------------------------------------
    # Logging (never raises)
    # ------------------------------------------------------------------
    def _log_allowed(self, path: str, permission: Permission) -> None:
        if self._logger is None:
            return
        try:
            self._logger.log(
                SecurityEvent.SANDBOX_GATEWAY_ALLOWED,
                path=path,
                permission=permission.value,
                allowed=True,
                reason=ReasonCode.ALLOWED,
            )
        except Exception:  # noqa: BLE001
            pass

    def _log_denied(
        self,
        path: str,
        permission: Permission,
        check: PermissionCheck,
    ) -> None:
        if self._logger is None:
            return
        try:
            self._logger.log(
                SecurityEvent.SANDBOX_GATEWAY_DENIED,
                path=path,
                permission=permission.value,
                allowed=False,
                reason=ReasonCode.OTHER,
                reason_detail=check.reason,
            )
        except Exception:  # noqa: BLE001
            pass

    def _log_denied_raw(
        self, path: str, permission: Permission, reason_detail: str
    ) -> None:
        if self._logger is None:
            return
        try:
            self._logger.log(
                SecurityEvent.SANDBOX_GATEWAY_DENIED,
                path=path,
                permission=permission.value,
                allowed=False,
                reason=ReasonCode.OTHER,
                reason_detail=reason_detail,
            )
        except Exception:  # noqa: BLE001
            pass
