# agents/specialized/debugger/detection/signals.py

from __future__ import annotations

from typing import Any

from ..constants import PATCH_INPUT_KEYWORDS, PATCH_KEYWORDS, PATCH_TOOL_NAMES


def _signal_from_last_result(last_result: Any) -> bool:
    """Détecte les mots-clés patch dans last_result."""
    if not isinstance(last_result, str):
        return False

    lower = last_result.lower()
    return any(kw in lower for kw in PATCH_KEYWORDS)


def _signal_from_user_input(ctx: Any) -> bool:
    """Détecte les mots-clés patch dans user_input."""
    user_input = getattr(ctx, "user_input", "")
    if not isinstance(user_input, str):
        return False

    lower = user_input.lower()
    return any(kw in lower for kw in PATCH_INPUT_KEYWORDS)


def _signal_from_metadata_tools(metadata: dict[str, Any]) -> bool:
    """Détecte les tools patch dans tools_used ou last_tool."""
    tools_used = metadata.get("tools_used", [])
    if isinstance(tools_used, list):
        if any(tool in tools_used for tool in PATCH_TOOL_NAMES):
            return True

    last_tool = metadata.get("last_tool", "")
    if last_tool in PATCH_TOOL_NAMES:
        return True

    if "last_patch" in metadata:
        return True

    return False


def _signal_from_last_step(metadata: dict[str, Any]) -> bool:
    """Détecte un tool patch dans last_step."""
    last_step = metadata.get("last_step", {})
    if not isinstance(last_step, dict):
        return False

    tool = last_step.get("tool", "")
    return tool in PATCH_TOOL_NAMES


def detect_patch_signals(ctx: Any) -> bool:
    """
    Détecte si l'opération courante est liée à un patch.

    Suppose que les guards ont déjà écarté les cas bloquants.
    """
    last_result = getattr(ctx, "last_result", "")
    if _signal_from_last_result(last_result):
        return True

    if _signal_from_user_input(ctx):
        return True

    metadata = getattr(ctx, "metadata", {})
    if not isinstance(metadata, dict):
        return False

    if _signal_from_metadata_tools(metadata):
        return True

    if _signal_from_last_step(metadata):
        return True

    return False
