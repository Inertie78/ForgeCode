# agents/orchestrator/executor/logger/_path.py

"""Path and diff extraction from step results (robust to type)."""

from __future__ import annotations

import json
import re as _re
from typing import Any

_PATH_OUTPUT_PATTERN = _re.compile(
    r'(?:File written|path|written)[:\s]+([^\s,]+\.\w+)',
    _re.IGNORECASE,
)


def _extract_path_from_dict(d: dict) -> str | None:
    """Extract a file path from a dict-shaped result.

    Args:
        d: Result dict.

    Returns:
        The path string, or None if not found.
    """
    path = d.get("path")
    if path:
        return str(path)

    data = d.get("data")
    if isinstance(data, dict) and data.get("path"):
        return str(data["path"])

    metadata = d.get("metadata")
    if isinstance(metadata, dict) and metadata.get("path"):
        return str(metadata["path"])

    for key in ("output", "message"):
        text = str(d.get(key, "") or "")
        m = _PATH_OUTPUT_PATTERN.search(text)
        if m:
            return m.group(1)
    return None


def _extract_path_from_object(obj: Any) -> str | None:
    """Extract a file path from an object-shaped result.

    Args:
        obj: Result object (e.g. ToolResult).

    Returns:
        The path string, or None if not found.
    """
    path_attr = getattr(obj, "path", None)
    if path_attr:
        return str(path_attr)

    data_attr = getattr(obj, "data", None)
    if isinstance(data_attr, dict) and data_attr.get("path"):
        return str(data_attr["path"])

    metadata_attr = getattr(obj, "metadata", None)
    if isinstance(metadata_attr, dict) and metadata_attr.get("path"):
        return str(metadata_attr["path"])

    for attr in ("output", "message"):
        text = str(getattr(obj, attr, "") or "")
        m = _PATH_OUTPUT_PATTERN.search(text)
        if m:
            return m.group(1)
    return None


def _extract_path_from_result(result: Any) -> str | None:
    """Extract a file path from a result of any shape.

    Args:
        result: Result (string JSON, dict, or object).

    Returns:
        The path string, or None if not found.
    """
    if result is None:
        return None

    if isinstance(result, str):
        try:
            parsed = json.loads(result)
        except (ValueError, TypeError):
            return None
        return _extract_path_from_result(parsed)

    if isinstance(result, dict):
        return _extract_path_from_dict(result)

    return _extract_path_from_object(result)


def _extract_diff_from_result(result: Any) -> str | None:
    """Extract a unified diff from a result of any shape.

    Args:
        result: Result (string JSON, dict, or object).

    Returns:
        The unified diff, or None if not found.
    """
    if result is None:
        return None

    if isinstance(result, str):
        try:
            result = json.loads(result)
        except (ValueError, TypeError):
            return None

    if isinstance(result, dict):
        diff = result.get("diff") or result.get("patch")
        if diff and isinstance(diff, str):
            return diff

    return None


def _resolve_path(
    step_type: str,
    result: Any,
    step: dict | None,
    preview: str,
) -> str:
    """Resolve the file path for an edit step (3 priorities).

    Args:
        step_type: Step type (unused, kept for logging).
        result: Step result.
        step: The step dict (may be None).
        preview: JSON preview of the result (fallback).

    Returns:
        The resolved path, or an empty string if not found.
    """
    path = _extract_path_from_result(result)
    if not path and isinstance(step, dict):
        step_path = step.get("path")
        if step_path:
            path = str(step_path)
    if not path:
        m = _PATH_OUTPUT_PATTERN.search(preview)
        if m:
            path = m.group(1)
    return path or ""
