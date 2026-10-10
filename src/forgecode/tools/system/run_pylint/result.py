# tools/system/run_pylint/result.py

"""Construction du ToolResult final du tool run_pylint."""

from __future__ import annotations

import json
import re
from typing import Any

from forgecode.tools.base_tool import ToolResult


# Format pylint : "Your code has been rated at 9.87/10"
_SCORE_RE = re.compile(r"rated at\s+(-?\d+(?:\.\d+)?)/10")

# pylint renvoie du JSON structuré en stdout :
# [{"type": "convention", "module": "foo", "obj": "", "line": 12,
#   "column": 0, "endLine": ..., "endColumn": ...,
#   "path": "foo.py", "symbol": "missing-docstring",
#   "message": "...", "message-id": "C0116"}, ...]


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


def parse_score(stderr: str) -> float | None:
    """
    Extrait le score pylint depuis stderr.

    Retourne None si aucun score n'est détectable
    (ex : erreur fatale avant calcul du score).
    """
    if not stderr:
        return None
    match = _SCORE_RE.search(stderr)
    if match is None:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def parse_messages(stdout: str) -> list[dict[str, Any]]:
    """
    Parse la sortie JSON de pylint.

    Retourne une liste vide si stdout est vide ou invalide.
    """
    if not stdout or not stdout.strip():
        return []
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    return [msg for msg in data if isinstance(msg, dict)]


def _compute_stats(messages: list[dict[str, Any]]) -> dict[str, int]:
    """Agrège les messages par type (convention, warning, error, refactor, fatal, info)."""
    stats: dict[str, int] = {
        "convention": 0,
        "warning": 0,
        "error": 0,
        "refactor": 0,
        "fatal": 0,
        "info": 0,
    }
    for msg in messages:
        kind = str(msg.get("type", "")).lower()
        if kind in stats:
            stats[kind] += 1
    stats["total"] = len(messages)
    return stats


def build_result(
    returncode: int,
    stdout: str,
    stderr: str,
    truncated: bool,
    timeout: int,
    cwd: Any,
    path: str,
    fail_under: float,
) -> ToolResult:
    """
    Construit le ToolResult final du tool run_pylint.

    Règles :
        - si le score est introuvable → success=False (erreur fatale probable)
        - si score >= fail_under → success=True
        - sinon → success=False avec motif lisible
    """
    messages = parse_messages(stdout)
    stats = _compute_stats(messages)
    score = parse_score(stderr)

    if score is None:
        return ToolResult(
            success=False,
            output={
                "score": None,
                "messages": messages,
                "stats": stats,
                "raw_stderr": stderr,
            },
            error="pylint did not return a score (fatal error?)",
            metadata={
                "returncode": returncode,
                "timeout": timeout,
                "truncated": truncated,
                "cwd": str(cwd),
                "path": path,
                "fail_under": fail_under,
            },
        )

    success = score >= fail_under

    error: str | None = None
    if not success:
        error = f"pylint score {score:.2f} < {fail_under:.2f}"

    return ToolResult(
        success=success,
        output={
            "score": score,
            "messages": messages,
            "stats": stats,
        },
        error=error,
        metadata={
            "returncode": returncode,
            "timeout": timeout,
            "truncated": truncated,
            "cwd": str(cwd),
            "path": path,
            "fail_under": fail_under,
        },
    )


__all__ = [
    "error_result",
    "parse_score",
    "parse_messages",
    "build_result",
]
