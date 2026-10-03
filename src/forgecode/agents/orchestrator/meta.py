# agents/orchestrator/meta.py

from __future__ import annotations

from typing import Any


def default_meta() -> dict[str, Any]:
    """Structure minimale des métadonnées."""
    return {
        "rollback": False,
        "errors_detected": 0,
        "debugger_fix_applied": False,
        "retry_count": 0,
        "timeline": [],
    }


def normalize_meta(meta: Any) -> dict[str, Any]:
    """Normalise les métadonnées produites par planner_flow."""
    defaults = default_meta()

    if not isinstance(meta, dict):
        return defaults

    normalized = {**defaults, **meta}

    try:
        normalized["errors_detected"] = int(
            normalized.get("errors_detected", 0)
        )
    except (TypeError, ValueError):
        normalized["errors_detected"] = 0

    try:
        normalized["retry_count"] = int(
            normalized.get("retry_count", 0)
        )
    except (TypeError, ValueError):
        normalized["retry_count"] = 0

    normalized["rollback"] = bool(
        normalized.get("rollback", False)
    )
    normalized["debugger_fix_applied"] = bool(
        normalized.get("debugger_fix_applied", False)
    )

    if not isinstance(normalized.get("timeline"), list):
        normalized["timeline"] = []

    return normalized
