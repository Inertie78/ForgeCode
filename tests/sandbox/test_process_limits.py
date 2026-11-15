# tests/sandbox/test_process_limits.py

"""Tests for forgecode.sandbox.process_limits."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import FrozenInstanceError

import pytest

from forgecode.sandbox.process_limits import (
    ProcessLimits,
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
        """apply_limits() ne lève pas d'exception.

        Exécuté dans un sous-processus : apply_limits() applique des
        rlimit au processus courant (RLIMIT_CPU, RLIMIT_AS,
        RLIMIT_FSIZE). Ces limites persistent après l'appel et
        tueraient le processus pytest (ou le worker xdist) si on les
        appliquait directement.

        Le sous-processus hérite des limites, les applique, et meurt
        avec elles. Le processus pytest n'est pas affecté.
        """
        script = (
            "from forgecode.sandbox.process_limits import "
            "ProcessLimits, apply_limits; "
            "apply_limits(ProcessLimits()); "
            "print('OK')"
        )
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        assert result.returncode == 0, (
            f"apply_limits() a échoué :\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )
        assert "OK" in result.stdout


class TestMakePreexec:
    def test_returns_callable(self) -> None:
        """make_preexec() retourne une fonction callable."""
        preexec = make_preexec(ProcessLimits())
        assert callable(preexec)

    def test_preexec_is_inert_when_called_directly(self) -> None:
        """preexec() ne lève pas d'exception et n'affecte pas pytest.

        Exécuté dans un sous-processus : preexec() applique des rlimit
        au processus courant. Même avec des limites très permissives,
        il vaut mieux isoler l'appel dans un sous-processus pour ne
        pas risquer d'affecter le processus pytest.
        """
        script = (
            "from forgecode.sandbox.process_limits import "
            "ProcessLimits, make_preexec; "
            "inert = ProcessLimits("
            "cpu_s=10_000, "
            "mem_bytes=64 * 1024**3, "
            "fsize_bytes=64 * 1024**3"
            "); "
            "preexec = make_preexec(inert); "
            "preexec(); "
            "print('OK')"
        )
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        assert result.returncode == 0, (
            f"preexec() a échoué :\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )
        assert "OK" in result.stdout
