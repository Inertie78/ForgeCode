# sandbox/confirmations.py

"""User confirmation mechanism for critical ForgeCode actions.

Provides an injectable, async ``ConfirmationProvider`` protocol with
three built-in implementations:

- :class:`AutoConfirm`    — accepts everything (tests, automation).
- :class:`DenyAllConfirm` — refuses everything (CI, dry-run).
- :class:`CallbackConfirm`— wraps a user-provided callable.

:class:`ConfirmationManager` orchestrates the flow:

- ``LOW`` severity   -> auto-accepted (still logged for audit).
- ``MEDIUM``         -> delegates to the provider.
- ``HIGH``           -> delegates to the provider, no auto-accept.

Fail-safe design:

- Provider exceptions -> **deny** (never grant on error).
- Provider timeouts   -> **deny** (never grant on hang).
- Every decision is logged via :class:`SecurityLogger` (if provided),
  never with raw sensitive details (paths/commands are hashed there).

No CLI coupling: the callback / provider is injected by the caller.
"""

from __future__ import annotations

import asyncio
import inspect
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Awaitable, Callable, Protocol, runtime_checkable

from forgecode.sandbox.security_logs import (
    ReasonCode,
    SecurityEvent,
    SecurityLogger,
)


# ---------------------------------------------------------------------------
# Severity
# ---------------------------------------------------------------------------
class Severity(Enum):
    """Severity of a confirmation request."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ConfirmationRequest:
    """Immutable confirmation request passed to a provider.

    Attributes:
        action: Short action identifier (e.g. ``"delete-many"``).
        details: Structured payload (must be JSON-serializable).
        severity: Severity level.
        request_id: Stable identifier for correlation with logs.
    """

    action: str
    details: dict[str, Any] = field(default_factory=dict)
    severity: Severity = Severity.MEDIUM
    request_id: str = field(default_factory=lambda: uuid.uuid4().hex)


# ---------------------------------------------------------------------------
# Provider protocol
# ---------------------------------------------------------------------------
@runtime_checkable
class ConfirmationProvider(Protocol):
    """Async protocol for confirmation providers."""

    async def confirm(self, request: ConfirmationRequest) -> bool:
        """Return True to accept, False to deny. May raise (-> deny)."""
        ...


# ---------------------------------------------------------------------------
# Built-in providers
# ---------------------------------------------------------------------------
class AutoConfirm:
    """Accepts every request (tests, automation)."""

    async def confirm(self, request: ConfirmationRequest) -> bool:  # noqa: ARG002
        return True


class DenyAllConfirm:
    """Refuses every request (CI, dry-run)."""

    async def confirm(self, request: ConfirmationRequest) -> bool:  # noqa: ARG002
        return False


class CallbackConfirm:
    """Wraps a user-provided callable (sync or async).

    The callable receives a :class:`ConfirmationRequest` and returns
    a boolean (or an awaitable of boolean). Sync callables are run in
    a thread to avoid blocking the event loop.
    """

    def __init__(
        self,
        callback: Callable[[ConfirmationRequest], bool | Awaitable[bool]],
    ) -> None:
        self._callback = callback

    async def confirm(self, request: ConfirmationRequest) -> bool:
        # Detect coroutine *without* calling the callback, so it is
        # invoked exactly once (sync or async path).
        if inspect.iscoroutinefunction(self._callback):
            return bool(await self._callback(request))
        return bool(await asyncio.to_thread(self._callback, request))


# ---------------------------------------------------------------------------
# Manager
# ---------------------------------------------------------------------------
class ConfirmationManager:
    """Orchestrates the confirmation flow.

    Args:
        provider: Injected provider (see built-ins).
        logger: Optional :class:`SecurityLogger` for audit trail.
        timeout_s: Hard timeout for provider calls (fail-safe deny).
    """

    DEFAULT_TIMEOUT_S: float = 30.0

    def __init__(
        self,
        provider: ConfirmationProvider,
        *,
        logger: SecurityLogger | None = None,
        timeout_s: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        self._provider = provider
        self._logger = logger
        self._timeout_s = timeout_s

    async def request(
        self,
        action: str,
        details: dict[str, Any] | None = None,
        severity: Severity = Severity.MEDIUM,
    ) -> bool:
        """Request a confirmation. Never raises.

        Returns True if accepted, False otherwise (including provider
        error or timeout).
        """
        req = ConfirmationRequest(
            action=action,
            details=details or {},
            severity=severity,
        )
        self._log_request(req)

        # LOW severity: auto-accept (still logged).
        if req.severity is Severity.LOW:
            self._log_decision(req, allowed=True, reason="AUTO_LOW")
            return True

        # MEDIUM / HIGH: delegate to provider with timeout + fail-safe.
        try:
            result = await asyncio.wait_for(
                self._provider.confirm(req),
                timeout=self._timeout_s,
            )
            allowed = bool(result)
            reason = "PROVIDER_GRANTED" if allowed else "PROVIDER_DENIED"
        except asyncio.TimeoutError:
            allowed = False
            reason = "TIMEOUT"
        except Exception:  # noqa: BLE001 - fail-safe deny
            allowed = False
            reason = "PROVIDER_ERROR"

        self._log_decision(req, allowed=allowed, reason=reason)
        return allowed

    # ------------------------------------------------------------------
    # Logging helpers (never raise)
    # ------------------------------------------------------------------
    def _log_request(self, req: ConfirmationRequest) -> None:
        if self._logger is None:
            return
        try:
            self._logger.log(
                SecurityEvent.CONFIRMATION_REQUESTED,
                allowed=False,  # not a decision yet
                reason=ReasonCode.OTHER,
                request_id=req.request_id,
                action=req.action,
                severity=req.severity.value,
            )
        except Exception:  # noqa: BLE001
            pass

    def _log_decision(
        self,
        req: ConfirmationRequest,
        *,
        allowed: bool,
        reason: str,
    ) -> None:
        if self._logger is None:
            return
        try:
            self._logger.log(
                SecurityEvent.CONFIRMATION_GRANTED
                if allowed
                else SecurityEvent.CONFIRMATION_DENIED,
                allowed=allowed,
                reason=reason,
                request_id=req.request_id,
                action=req.action,
                severity=req.severity.value,
            )
        except Exception:  # noqa: BLE001
            pass
