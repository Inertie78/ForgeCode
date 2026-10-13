# benchmarks/agentic/sandbox/pytest_runner.py

"""Lancement de pytest + parsing granulaire du score externe."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Optional

from .constants import (
    _PYTEST_ERROR_RE,
    _PYTEST_FAILED_RE,
    _PYTEST_PASSED_RE,
)
from .environ import _clean_env, _make_preexec_fn, _python_executable


# ---------------------------------------------------------------------------
# PARSING DU SCORE EXTERNE
# ---------------------------------------------------------------------------


def _parse_external_score(output: str) -> Optional[float]:
    """
    Extrait le ratio de tests passés depuis la sortie pytest.

    Ex :
        "17 passed, 7 failed"       → 17/24 ≈ 0.708
        "24 passed"                 → 1.0
        "0 passed, 24 failed"       → 0.0

    Returns:
        Ratio ∈ [0, 1], ou None si aucun test détecté.
    """
    if not output:
        return None

    passed = 0
    failed = 0
    errors = 0

    if m := _PYTEST_PASSED_RE.search(output):
        passed = int(m.group(1))
    if m := _PYTEST_FAILED_RE.search(output):
        failed = int(m.group(1))
    if m := _PYTEST_ERROR_RE.search(output):
        errors = int(m.group(1))

    total = passed + failed + errors
    if total == 0:
        return None

    return passed / total


# ---------------------------------------------------------------------------
# CONSTRUCTION DE LA COMMANDE
# ---------------------------------------------------------------------------


def _build_pytest_cmd(test_filename: str) -> list[str]:
    """Construit la commande pytest."""
    return [
        _python_executable(),
        "-I",
        "-m",
        "pytest",
        test_filename,
        "-q",
        "--no-header",
        "-p",
        "no:cacheprovider",
    ]


def _decode_exc_output(value: object) -> str:
    """Décode une sortie d'exception (bytes ou str) en str."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


# ---------------------------------------------------------------------------
# LANCEMENT
# ---------------------------------------------------------------------------


def _run_pytest_subprocess(
    cmd: list[str],
    tmpdir: Path,
    timeout_s: float,
) -> tuple[int, str, str, bool, Optional[str]]:
    """
    Lance pytest et capture stdout/stderr.

    Returns:
        (exit_code, stdout, stderr, timed_out, error)
    """
    timed_out = False
    exit_code = -1
    stdout = ""
    stderr = ""
    error: Optional[str] = None

    try:
        proc = subprocess.run(  # noqa: S603
            cmd,
            cwd=tmpdir,
            env=_clean_env(),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
            preexec_fn=_make_preexec_fn(),
        )
        exit_code = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        error = f"Timeout after {timeout_s}s"
        stdout = _decode_exc_output(exc.stdout)
        stderr = _decode_exc_output(exc.stderr)
    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"

    return exit_code, stdout, stderr, timed_out, error


def _run_pytest(
    tmpdir: Path,
    test_filename: str,
    timeout_s: float,
) -> tuple[bool, int, str, str, bool, Optional[str], float]:
    """
    Lance pytest sur un fichier de test dans le sandbox.

    Returns:
        (passed, exit_code, stdout, stderr, timed_out, error, duration_s)
    """
    cmd = _build_pytest_cmd(test_filename)
    start = time.perf_counter()
    exit_code, stdout, stderr, timed_out, error = _run_pytest_subprocess(
        cmd, tmpdir, timeout_s,
    )
    duration_s = time.perf_counter() - start
    passed = (not timed_out) and exit_code == 0 and error is None
    return passed, exit_code, stdout, stderr, timed_out, error, duration_s
