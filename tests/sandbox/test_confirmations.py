# tests/sandbox/test_confirmations.py

"""Tests for forgecode.sandbox.confirmations."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from forgecode.sandbox.confirmations import (
    AutoConfirm,
    CallbackConfirm,
    ConfirmationManager,
    ConfirmationRequest,
    DenyAllConfirm,
    Severity,
)
from forgecode.sandbox.security_logs import SecurityLogger


# ---------------------------------------------------------------------------
# Providers
# ---------------------------------------------------------------------------
class TestAutoConfirm:
    @pytest.mark.asyncio
    async def test_accepts_everything(self) -> None:
        provider = AutoConfirm()
        req = ConfirmationRequest(action="delete", severity=Severity.HIGH)
        assert await provider.confirm(req) is True


class TestDenyAllConfirm:
    @pytest.mark.asyncio
    async def test_refuses_everything(self) -> None:
        provider = DenyAllConfirm()
        req = ConfirmationRequest(action="delete", severity=Severity.LOW)
        assert await provider.confirm(req) is False


class TestCallbackConfirm:
    @pytest.mark.asyncio
    async def test_sync_callback(self) -> None:
        calls: list[ConfirmationRequest] = []

        def cb(req: ConfirmationRequest) -> bool:
            calls.append(req)
            return True

        provider = CallbackConfirm(cb)
        req = ConfirmationRequest(action="test")
        assert await provider.confirm(req) is True
        assert len(calls) == 1

    @pytest.mark.asyncio
    async def test_async_callback(self) -> None:
        async def cb(req: ConfirmationRequest) -> bool:
            return False

        provider = CallbackConfirm(cb)
        req = ConfirmationRequest(action="test")
        assert await provider.confirm(req) is False


# ---------------------------------------------------------------------------
# Manager — severity policies
# ---------------------------------------------------------------------------
class TestManagerSeverity:
    @pytest.mark.asyncio
    async def test_low_auto_accepted(self) -> None:
        provider = DenyAllConfirm()  # would deny if called
        mgr = ConfirmationManager(provider)
        assert await mgr.request("test", severity=Severity.LOW) is True

    @pytest.mark.asyncio
    async def test_medium_delegates(self) -> None:
        mgr = ConfirmationManager(AutoConfirm())
        assert await mgr.request("test", severity=Severity.MEDIUM) is True

    @pytest.mark.asyncio
    async def test_high_delegates(self) -> None:
        mgr = ConfirmationManager(DenyAllConfirm())
        assert await mgr.request("test", severity=Severity.HIGH) is False


# ---------------------------------------------------------------------------
# Manager — fail-safe
# ---------------------------------------------------------------------------
class TestManagerFailSafe:
    @pytest.mark.asyncio
    async def test_provider_error_denies(self) -> None:
        class BoomProvider:
            async def confirm(self, request: ConfirmationRequest) -> bool:
                raise RuntimeError("boom")

        mgr = ConfirmationManager(BoomProvider())
        assert await mgr.request("test", severity=Severity.HIGH) is False

    @pytest.mark.asyncio
    async def test_timeout_denies(self) -> None:
        class SlowProvider:
            async def confirm(self, request: ConfirmationRequest) -> bool:
                await asyncio.sleep(10)
                return True

        mgr = ConfirmationManager(SlowProvider(), timeout_s=0.05)
        assert await mgr.request("test", severity=Severity.HIGH) is False


# ---------------------------------------------------------------------------
# Manager — logging
# ---------------------------------------------------------------------------
class TestManagerLogging:
    @pytest.mark.asyncio
    async def test_request_and_decision_logged(self, tmp_path: Path) -> None:
        log_dir = tmp_path / "sec"
        logger = SecurityLogger(log_dir=log_dir)
        mgr = ConfirmationManager(AutoConfirm(), logger=logger)

        await mgr.request("delete", details={"n": 5}, severity=Severity.HIGH)

        lines = [
            json.loads(line)
            for line in (log_dir / "security.log").read_text().splitlines()
            if line.strip()
        ]
        events = [rec["event"] for rec in lines]
        assert "confirmation_requested" in events
        assert "confirmation_granted" in events
        # request_id present in both
        ids = {rec.get("request_id") for rec in lines}
        assert len(ids) == 1  # same request_id for request+decision

    @pytest.mark.asyncio
    async def test_low_severity_logged_as_auto(self, tmp_path: Path) -> None:
        log_dir = tmp_path / "sec"
        logger = SecurityLogger(log_dir=log_dir)
        mgr = ConfirmationManager(DenyAllConfirm(), logger=logger)

        await mgr.request("cleanup", severity=Severity.LOW)

        lines = [
            json.loads(line)
            for line in (log_dir / "security.log").read_text().splitlines()
            if line.strip()
        ]
        granted = [rec for rec in lines if rec["event"] == "confirmation_granted"]
        assert len(granted) == 1
        assert granted[0]["reason"] == "AUTO_LOW"
