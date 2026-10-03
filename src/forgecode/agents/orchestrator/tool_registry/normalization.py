# agents/orchestrator/tool_registry/normalization.py

"""Normalisation des résultats de tools vers ToolResult."""

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import ToolResult


def _extract_dict_output(result: dict[str, Any]) -> Any:
    """Extrait la sortie principale d'un résultat dict."""
    for key in ("output", "patch", "stdout"):
        if key in result:
            return result[key]
    return result


def _extract_dict_metadata(result: dict[str, Any]) -> dict[str, Any]:
    """Extrait les métadonnées d'un résultat dict."""
    excluded_keys = {"success", "output", "error"}
    return {
        key: value
        for key, value in result.items()
        if key not in excluded_keys
    }


def _normalize_dict_result(
    tool_name: str,
    result: dict[str, Any],
) -> ToolResult:
    """Normalise un résultat historique sous forme de dict."""
    error = result.get("error")
    success = bool(result.get("success", not bool(error)))
    output = _extract_dict_output(result)
    metadata = _extract_dict_metadata(result)

    return ToolResult(
        success=success,
        output=output,
        error=str(error) if error else None,
        metadata={"tool": tool_name, **metadata},
    )


def _normalize_string_result(
    tool_name: str,
    result: str,
) -> ToolResult:
    """Normalise un résultat texte."""
    return ToolResult(
        success=True,
        output=result,
        metadata={
            "tool": tool_name,
            "legacy_result_type": "str",
        },
    )


def _normalize_none_result(tool_name: str) -> ToolResult:
    """Normalise un résultat None."""
    return ToolResult(
        success=True,
        output=None,
        metadata={"tool": tool_name},
    )


def _normalize_other_result(
    tool_name: str,
    result: Any,
) -> ToolResult:
    """Normalise un résultat arbitraire."""
    return ToolResult(
        success=True,
        output=result,
        metadata={
            "tool": tool_name,
            "legacy_result_type": type(result).__name__,
        },
    )


def normalize_result(
    tool_name: str,
    result: Any,
) -> ToolResult:
    """
    Convertit les différents formats historiques vers ToolResult.
    """
    if isinstance(result, ToolResult):
        return result

    if isinstance(result, dict):
        return _normalize_dict_result(tool_name, result)

    if isinstance(result, str):
        return _normalize_string_result(tool_name, result)

    if result is None:
        return _normalize_none_result(tool_name)

    return _normalize_other_result(tool_name, result)


__all__ = ["normalize_result"]
