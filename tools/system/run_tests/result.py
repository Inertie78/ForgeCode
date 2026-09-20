# tools/system/run_tests/result.py

"""Construction du ToolResult final du tool run_tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.base_tool import ToolResult

from .report import parse_raw_output


# Codes de sortie officiels pytest
# https://docs.pytest.org/en/stable/reference/exit-codes.html
PYTEST_EXIT_STATUS = {
    0: "PASSED",       # Tous les tests passent (ou aucun test, ambigu)
    1: "FAILED",       # Des tests ont échoué
    2: "INTERRUPTED",  # Interrompu par l'utilisateur (ou erreur interne)
    3: "INTERNAL_ERROR",
    4: "USAGE_ERROR",
    5: "NO_TESTS",     # Aucun test collecté
}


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


def _resolve_summary(
    summary: dict[str, object],
    raw_output: str,
) -> dict[str, object]:
    """
    Résout le summary en cascade :

    1. Si le XML est exploitable (tests > 0) → utiliser tel quel.
    2. Si le XML est vide mais raw_output contient des compteurs → fallback.
    3. Sinon, summary inchangé (probablement vide).
    """
    if summary.get("error"):
        # XML illisible → fallback immédiat
        return _fallback_summary(summary, raw_output)

    tests = summary.get("tests")
    if isinstance(tests, int) and tests > 0:
        # XML exploitable, on garde
        return summary

    # tests == 0 ou absent → tenter le fallback texte
    fallback = parse_raw_output(raw_output)
    if fallback["passed"] or fallback["failed"] or fallback["errors"]:
        return {
            "tests": (
                fallback["passed"]
                + fallback["failed"]
                + fallback["errors"]
                + fallback["skipped"]
            ),
            "passed": fallback["passed"],
            "failed": fallback["failed"],
            "errors": fallback["errors"],
            "skipped": fallback["skipped"],
            "duration": summary.get("duration", 0.0),
            "source": "raw_output_fallback",
        }

    return summary


def _fallback_summary(
    summary: dict[str, object],
    raw_output: str,
) -> dict[str, object]:
    """Construit un summary de secours depuis raw_output."""
    fallback = parse_raw_output(raw_output)
    return {
        "tests": (
            fallback["passed"]
            + fallback["failed"]
            + fallback["errors"]
            + fallback["skipped"]
        ),
        "passed": fallback["passed"],
        "failed": fallback["failed"],
        "errors": fallback["errors"],
        "skipped": fallback["skipped"],
        "duration": 0.0,
        "source": "raw_output_fallback",
        "error": summary.get("error"),
    }


def _resolve_status(
    summary: dict[str, object],
    returncode: int | None,
) -> tuple[str, bool, str | None]:
    """
    Détermine (status, success, error) à partir du summary et du returncode.

    Règles :
        1. returncode 5 → NO_TESTS
        2. returncode 2 → INTERRUPTED/ERRORS selon summary
        3. returncode 0 + tests passés → PASSED
        4. returncode 0 + tests échoués → FAILED (cas rare)
        5. returncode 1 → FAILED
        6. returncode non-standard → FAILED
        7. returncode None → INTERNAL_ERROR
    """
    tests = summary.get("tests", 0)
    failed = summary.get("failed", 0)
    errors = summary.get("errors", 0)

    # Cas 1 : aucun test collecté (code officiel pytest = 5)
    if returncode == 5:
        return "NO_TESTS", False, "No tests were collected."

    # Cas 2 : erreur de collection (returncode 2)
    # pytest retourne 2 pour : interruption, erreur de collection, erreur interne
    if returncode == 2:
        if isinstance(errors, int) and errors > 0:
            return "ERRORS", False, f"Collection error: {errors} error(s)."
        return "INTERRUPTED", False, "Test run was interrupted."

    # Cas 3 : tout va bien
    if returncode == 0:
        if isinstance(failed, int) and failed > 0:
            # Rare : pytest retourne 0 malgré des failed (bug ?)
            return "FAILED", False, f"{failed} test(s) failed."
        if isinstance(errors, int) and errors > 0:
            return "ERRORS", False, f"{errors} error(s) during tests."

        # Cas ambigu : pas de tests trouvés mais returncode 0
        if isinstance(tests, int) and tests == 0:
            # Vérifier si le rapport signale des tests via fallback
            if summary.get("source") == "raw_output_fallback":
                # Fallback a trouvé quelque chose → considérer comme PASSED
                return "PASSED", True, None
            # Vraiment aucun test
            return "NO_TESTS", False, "No tests were found."

        return "PASSED", True, None

    # Cas 4 : échec classique (returncode 1)
    if returncode == 1:
        total_failed = (
            (failed if isinstance(failed, int) else 0)
            + (errors if isinstance(errors, int) else 0)
        )
        msg = f"{total_failed} test(s) failed." if total_failed else "Tests failed."
        return "FAILED", False, msg

    # Cas 5 : returncode inattendu
    if returncode is not None:
        return (
            "FAILED",
            False,
            f"pytest exited with unexpected code {returncode}.",
        )

    # Cas 6 : pas de returncode
    return "INTERNAL_ERROR", False, "Tests terminated unexpectedly."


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
    # Étape 1 : résoudre le summary (XML + fallback)
    resolved_summary = _resolve_summary(summary, raw_output)

    # Étape 2 : déterminer le status
    status, success, error = _resolve_status(resolved_summary, returncode)

    return ToolResult(
        success=success,
        output={
            "summary": resolved_summary,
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
