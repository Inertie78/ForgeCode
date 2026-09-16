# tools/system/run_tests/result.py

"""Construction du ToolResult final du tool run_tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.base_tool import ToolResult

from .report import is_empty_report


def error_result(
    message: str,
    metadata: dict[str, Any] | None = None,
) -> ToolResult:
    """Construit un ToolResult d'erreur uniforme."""
    return ToolResult(
        success=False,
        output=None,
        error=message,
        metadata=metadata or {},
    )


def _resolve_status(
    summary: dict[str, object],
    returncode: int | None,
) -> tuple[str, bool, str | None]:
    """
    Détermine (status, success, error) à partir du summary et du returncode.

    Priorité :
        1. Rapport illisible → FAIL
        2. Aucun test → NO_TESTS
        3. returncode == 0 → PASS
        4. returncode non-None → FAIL
        5. returncode None → FAIL (arrêt inattendu)
    """
    tests = summary.get("tests")
    failures = summary.get("failed", 0)
    errors = summary.get("errors", 0)

    if "error" in summary:
        return "FAIL", False, str(summary["error"])

    if is_empty_report(tests, failures, errors):
        return "NO_TESTS", True, None

    if returncode == 0:
        return "PASS", True, None

    if returncode is not None:
        error = (
            "Tests failed."
            if failures
            else "Test execution failed."
        )
        return "FAIL", False, error

    return "FAIL", False, "Tests terminated unexpectedly."


def build_result(
    returncode: int | None,
    raw_output: str,
    summary: dict[str, object],
    truncated: bool,
    timeout: int,
    cwd: Path,
    report_path: Path,
) -> ToolResult:
    """Construit le résultat final du tool."""
    status, success, error = _resolve_status(summary, returncode)

    return ToolResult(
        success=success,
        output={
            "summary": summary,
            "raw_output": raw_output,
        },
        error=error,
        metadata={
            "status": status,
            "returncode": returncode,
            "timeout": timeout,
            "truncated": truncated,
            "cwd": str(cwd),
            "report_path": str(report_path),
        },
    )


__all__ = ["error_result", "build_result"]
