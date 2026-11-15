# sandbox/security_logs.py

"""Structured security logger for ForgeCode sandbox.

Append-only JSON-lines logger dedicated to security decisions:

- One JSON object per line (parseable, filtrable, observability-friendly)
- **Never logs raw paths**: paths are hashed (sha256, 16 hex chars)
  to prevent leaking secrets (SSH keys, tokens, .env contents, ...)
- **Never logs raw exceptions**: reasons are normalized to a code
  (``PATH_TRAVERSAL``, ``PROTECTED_DIR``, ...) with an optional
  ``reason_detail`` that callers must sanitize themselves
- **Never raises**: logging failures must not break the caller
- Rotation: 10 MB x 5 backups, ``delay=True`` (no empty file at init)

The logger is intentionally decoupled from :class:`logging.Logger`
to keep the security trail isolated from application logs.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import logging
from datetime import datetime, timezone
from enum import Enum
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from forgecode.core.constants import SECURITY_LOGS_DIR


__all__ = [
    "ReasonCode",
    "SecurityEvent",
    "SecurityLogger",
    "hash_path",
]


# ---------------------------------------------------------------------------
# Event types
# ---------------------------------------------------------------------------
class SecurityEvent(Enum):
    """Typed security events emitted by ForgeCode."""

    PERMISSION_CHECK = "permission_check"
    COMMAND_BLOCKED = "command_blocked"
    PATH_REJECTED = "path_rejected"
    CONFIRMATION_REQUESTED = "confirmation_requested"
    CONFIRMATION_GRANTED = "confirmation_granted"
    CONFIRMATION_DENIED = "confirmation_denied"
    SANDBOX_GATEWAY_ALLOWED = "sandbox_gateway_allowed"
    SANDBOX_GATEWAY_DENIED = "sandbox_gateway_denied"


# ---------------------------------------------------------------------------
# Reason codes — normalized, never free-form
# ---------------------------------------------------------------------------
class ReasonCode:
    """Normalized reason codes for security decisions.

    Using constants (not raw strings) keeps the trail queryable and
    prevents accidental leakage of sensitive details in log lines.
    """

    ALLOWED = "ALLOWED"
    DENIED_PATH = "DENIED_PATH"
    NOT_IN_ALLOWED_PATHS = "NOT_IN_ALLOWED_PATHS"
    EXECUTE_DISABLED = "EXECUTE_DISABLED"
    DELETE_DISABLED = "DELETE_DISABLED"
    EMPTY_PATH = "EMPTY_PATH"
    ABSOLUTE_PATH = "ABSOLUTE_PATH"
    PATH_TRAVERSAL = "PATH_TRAVERSAL"
    PROTECTED_DIR = "PROTECTED_DIR"
    DOUBLE_PREFIX = "DOUBLE_PREFIX"
    OUTSIDE_SANDBOX = "OUTSIDE_SANDBOX"
    COMMAND_FORBIDDEN = "COMMAND_FORBIDDEN"
    OTHER = "OTHER"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def hash_path(path: str) -> str:
    """Return a short, stable hash of ``path`` (never the raw path).

    The hash is deterministic across processes and platforms, so
    correlated events can be joined without ever persisting the path.
    """
    digest = hashlib.sha256(path.encode("utf-8")).hexdigest()
    return digest[:16]


# Monotonic counter for logger names — never reused, unlike id(self).
# This guarantees that two SecurityLogger instances always map to two
# distinct logging.Logger objects, even if Python reuses an object's
# memory address after garbage collection.
_logger_counter = itertools.count()


# ---------------------------------------------------------------------------
# SecurityLogger
# ---------------------------------------------------------------------------
class SecurityLogger:
    """Append-only JSON-lines security logger.

    The logger never raises. Any I/O or serialization failure is
    silently swallowed (after an attempt to log it once via the
    standard ``logging`` module, best-effort).
    """

    DEFAULT_LOG_DIR: Path = SECURITY_LOGS_DIR
    DEFAULT_FILENAME: str = "security.log"
    MAX_BYTES: int = 10 * 1024 * 1024
    BACKUP_COUNT: int = 5

    def __init__(self, log_dir: str | Path | None = None) -> None:
        self._log_dir = Path(log_dir) if log_dir else self.DEFAULT_LOG_DIR
        self._logger_name = f"forgecode.security.{next(_logger_counter)}"
        self._logger = self._build_logger()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def log(
        self,
        event: SecurityEvent,
        *,
        path: str = "",
        permission: str = "",
        allowed: bool,
        reason: str = ReasonCode.OTHER,
        reason_detail: str = "",
        **extra: Any,
    ) -> None:
        """Emit one security event as a single JSON line.

        Args:
            event: Typed event.
            path: Raw path (will be hashed, never persisted raw).
            permission: Operation name (e.g. ``"read"``).
            allowed: Whether the action was permitted.
            reason: Normalized reason code (see ``ReasonCode``).
            reason_detail: Optional sanitized detail. Callers are
                responsible for ensuring it contains no secrets.
            **extra: Additional structured fields (must be JSON-serializable).
        """
        try:
            record = self._build_record(
                event, path, permission, allowed,
                reason, reason_detail, extra,
            )
            self._logger.info(json.dumps(record, ensure_ascii=False))
        except Exception:  # noqa: BLE001 - never break the caller
            self._log_fallback(event, allowed)

    def log_permission_check(
        self,
        check: Any,  # PermissionCheck (duck-typed to avoid circular import)
        path: str,
        permission: Any,  # Permission enum (duck-typed)
    ) -> None:
        """Log a ``PermissionManager.check()`` result."""
        reason = (
            ReasonCode.ALLOWED if check.allowed
            else _infer_reason(check.reason)
        )
        self.log(
            SecurityEvent.PERMISSION_CHECK,
            path=path,
            permission=getattr(permission, "value", str(permission)),
            allowed=check.allowed,
            reason=reason,
        )

    def log_blocked_command(self, command: str, reason: str) -> None:
        """Log a command blocked by shell security."""
        self.log(
            SecurityEvent.COMMAND_BLOCKED,
            allowed=False,
            reason=ReasonCode.COMMAND_FORBIDDEN,
            reason_detail=reason,
            command_hash=hash_path(command),
        )

    def log_path_rejected(self, path: str, reason: str) -> None:
        """Log a path rejected by the sandbox."""
        self.log(
            SecurityEvent.PATH_REJECTED,
            path=path,
            allowed=False,
            reason=reason,
        )

    # ------------------------------------------------------------------
    # Internal — record building
    # ------------------------------------------------------------------

    @staticmethod
    def _build_record(
        event: SecurityEvent,
        path: str,
        permission: str,
        allowed: bool,
        reason: str,
        reason_detail: str,
        extra: dict[str, Any],
    ) -> dict[str, Any]:
        """Build the JSON-serializable record for one event."""
        record: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event.value,
            "allowed": bool(allowed),
            "reason": str(reason),
        }
        if path:
            record["path_hash"] = hash_path(path)
        if permission:
            record["permission"] = permission
        if reason_detail:
            record["reason_detail"] = str(reason_detail)
        for key, value in extra.items():
            record[key] = value
        return record

    @staticmethod
    def _log_fallback(event: SecurityEvent, allowed: bool) -> None:
        """Best-effort fallback: plain warning via stdlib logging.

        No path, no reason_detail — nothing sensitive.
        """
        try:
            logging.getLogger(__name__).warning(
                "SecurityLogger failed to write event=%s allowed=%s",
                getattr(event, "value", "?"),
                allowed,
            )
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------------------
    # Internal — logger construction
    # ------------------------------------------------------------------

    def _build_logger(self) -> logging.Logger:
        """Build a dedicated logger with rotation and ``delay=True``.

        If the log directory cannot be created or the handler cannot
        be attached, a ``NullHandler`` is added so that ``logger.info``
        calls never raise ``No handlers could be found``. The logger
        then silently discards events (best-effort, no crash).
        """
        logger = logging.getLogger(self._logger_name)
        logger.setLevel(logging.INFO)
        logger.propagate = False

        if logger.handlers:
            return logger

        try:
            self._log_dir.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(
                self._log_dir / self.DEFAULT_FILENAME,
                maxBytes=self.MAX_BYTES,
                backupCount=self.BACKUP_COUNT,
                encoding="utf-8",
                delay=True,
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
        except Exception:  # noqa: BLE001
            # Fallback: NullHandler so logger.info() never raises.
            logger.addHandler(logging.NullHandler())

        return logger


# ---------------------------------------------------------------------------
# Reason inference (best-effort from PermissionManager free-form reason)
# ---------------------------------------------------------------------------

# Ordered list of (substring, reason_code) pairs. The first match wins.
# Keeping the table declarative makes _infer_reason trivially simple
# (one loop, no branching) and easy to extend.
_REASON_TABLE: tuple[tuple[str, str], ...] = (
    ("denied_paths", ReasonCode.DENIED_PATH),
    ("not in allowed_paths", ReasonCode.NOT_IN_ALLOWED_PATHS),
    ("allow_execute=false", ReasonCode.EXECUTE_DISABLED),
    ("allow_delete=false", ReasonCode.DELETE_DISABLED),
    ("empty path", ReasonCode.EMPTY_PATH),
    ("absolute", ReasonCode.ABSOLUTE_PATH),
    ("traversal", ReasonCode.PATH_TRAVERSAL),
    ("protected", ReasonCode.PROTECTED_DIR),
    ("double-prefix", ReasonCode.DOUBLE_PREFIX),
    ("starts with", ReasonCode.DOUBLE_PREFIX),
    ("outside sandbox", ReasonCode.OUTSIDE_SANDBOX),
    ("escapes", ReasonCode.OUTSIDE_SANDBOX),
)


def _infer_reason(free_form: str) -> str:
    """Best-effort mapping from a free-form reason to a normalized code.

    Uses a declarative table (``_REASON_TABLE``) so the function has
    complexity 2 (one loop + one return) instead of 10+ branches.
    """
    lowered = free_form.lower()
    for needle, code in _REASON_TABLE:
        if needle in lowered:
            return code
    return ReasonCode.OTHER
