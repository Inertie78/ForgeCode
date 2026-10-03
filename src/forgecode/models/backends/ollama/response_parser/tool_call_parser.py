# models/backends/ollama/response_parser/tool_call_parser.py

from __future__ import annotations

from typing import Any

from forgecode.models.core.base import ToolCall


# ---------------------------------------------------------------------------
# EXTRACTION BAS NIVEAU
# ---------------------------------------------------------------------------


def _extract_function_dict(
    tc: dict[str, Any],
) -> dict[str, Any] | None:
    """Retourne le sous-dict 'function' si présent."""
    function = tc.get("function")
    return function if isinstance(function, dict) else None


def _extract_name_and_arguments(
    tc: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """
    Extrait (name, arguments) depuis un tool_call dict.

    Supporte les deux formats :
        - {"function": {"name": ..., "arguments": ...}}
        - {"name": ..., "arguments": ...}
    """
    function = _extract_function_dict(tc)

    if function is not None:
        name = function.get("name", "")
        arguments = function.get("arguments", {})
    else:
        name = tc.get("name", "")
        arguments = tc.get("arguments", {})

    if not isinstance(name, str):
        name = ""

    if arguments is None or not isinstance(arguments, dict):
        arguments = {}

    return name, arguments


def _parse_one_tool_call(tc: Any) -> ToolCall | None:
    """Parse un tool_call dict unique."""
    if not isinstance(tc, dict):
        return None

    name, arguments = _extract_name_and_arguments(tc)

    return ToolCall(name=name, arguments=arguments)


def _parse_tool_call_list(tool_calls: Any) -> list[ToolCall]:
    """Parse une liste de tool_calls."""
    if not isinstance(tool_calls, list):
        return []

    result: list[ToolCall] = []

    for tc in tool_calls:
        parsed = _parse_one_tool_call(tc)
        if parsed is not None:
            result.append(parsed)

    return result


# ---------------------------------------------------------------------------
# EXTRACTION HAUT NIVEAU (formats spécifiques)
# ---------------------------------------------------------------------------


def _extract_from_message(message: Any) -> list[ToolCall]:
    """Extrait tool_calls depuis un objet message."""
    if not isinstance(message, dict):
        return []

    return _parse_tool_call_list(message.get("tool_calls", []))


def _extract_from_choice(choice: Any) -> list[ToolCall]:
    """Extrait tool_calls depuis un objet choice."""
    if not isinstance(choice, dict):
        return []

    return _extract_from_message(choice.get("message"))


def _extract_from_choices(choices: Any) -> list[ToolCall]:
    """Extrait tool_calls depuis un tableau choices."""
    if not isinstance(choices, list) or not choices:
        return []

    return _extract_from_choice(choices[0])


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def parse_tool_calls(res: Any) -> list[ToolCall]:
    """
    Extrait les tool calls depuis les principaux formats Ollama.

    Supporte :
        - message.tool_calls (Ollama natif)
        - choices[0].message.tool_calls (OpenAI-compatible)
    """
    if not isinstance(res, dict):
        return []

    calls: list[ToolCall] = []

    calls.extend(_extract_from_message(res.get("message")))
    calls.extend(_extract_from_choices(res.get("choices")))

    return calls
