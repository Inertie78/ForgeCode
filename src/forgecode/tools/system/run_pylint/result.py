# tools/system/run_pylint/result.py

"""Construction du ToolResult final du tool run_pylint.

Parsing de la sortie `--output-format=json2` de pylint (>= 2.16) :

    {
        "messages": [ {...}, ... ],
        "statistics": {
            "messageTypeCount": {
                "fatal": 0, "error": 0, "warning": 0,
                "refactor": 0, "convention": 0, "info": 0,
            },
            "modulesLinted": 4,
            "score": 10.0,
        }
    }
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.tools.base_tool import ToolResult


# ============================================================================
# PARSING
# ============================================================================


def parse_json2(stdout: str) -> tuple[list[dict[str, Any]], float | None]:
    """
    Parse la sortie json2 de pylint.

    Retourne :
        (messages, score)
        - messages : liste de dict (peut être vide)
        - score    : float ou None si non trouvé
    """
    if not stdout or not stdout.strip():
        return [], None

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return [], None

    if not isinstance(data, dict):
        return [], None

    # Messages
    raw_messages = data.get("messages", [])
    messages: list[dict[str, Any]] = []
    if isinstance(raw_messages, list):
        messages = [m for m in raw_messages if isinstance(m, dict)]

    # Score
    stats = data.get("statistics", {})
    score: float | None = None
    if isinstance(stats, dict):
        raw_score = stats.get("score")
        if isinstance(raw_score, (int, float)):
            score = float(raw_score)

    return messages, score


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


def _compute_stats(messages: list[dict[str, Any]]) -> dict[str, int]:
    """Agrège les messages par type."""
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
        - si le score est introuvable → success=False
        - si score >= fail_under → success=True
        - sinon → success=False avec motif lisible
    """
    messages, score = parse_json2(stdout)
    stats = _compute_stats(messages)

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
    "parse_json2",
    "build_result",
]
