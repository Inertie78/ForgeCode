# tests/sandbox/test_process_limits.py

"""Tests for forgecode.sandbox.process_limits."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from forgecode.sandbox.process_limits import (
    ProcessLimits,
    apply_limits,
    make_preexec,
)


class TestProcessLimits:
    def test_defaults(self) -> None:
        limits = ProcessLimits()
        assert limits.cpu_s == 15
        assert limits.mem_bytes == 2 * 1024**3
        assert limits.fsize_bytes == 64 * 1024**2

    def test_frozen(self) -> None:
        limits = ProcessLimits()
        with pytest.raises(FrozenInstanceError):
            limits.cpu_s = 30  # type: ignore[misc]


class TestApplyLimits:
    def test_does_not_raise(self) -> None:
        apply_limits(ProcessLimits())


class TestMakePreexec:
    def test_returns_callable(self) -> None:
        preexec = make_preexec(ProcessLimits())
        assert callable(preexec)

    def test_preexec_is_inert_when_called_directly(self) -> None:
        """Calling preexec() directly must not affect the current
        process in a way that breaks the test runner.

        We assert only that no exception is raised *before* applying
        limits; the actual ``setrlimit`` is deferred to the child
        process. To verify the preexec is safe to call without
        affecting pytest, we use a very permissive set of limits
        (no-op) — the real limits are tested via subprocess.
        """
        # Use extremely permissive limits so this test never
        # affects the pytest process.
        inert = ProcessLimits(
            cpu_s=10_000,
            mem_bytes=64 * 1024**3,     # 64 GiB
            fsize_bytes=64 * 1024**3,   # 64 GiB
        )
        preexec = make_preexec(inert)
        preexec()  # must not raise, must not SIGKILL pytest
