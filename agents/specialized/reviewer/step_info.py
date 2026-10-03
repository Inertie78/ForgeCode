# agents/specialized/reviewer/step_info.py

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import AUTO_APPROVE_STEP_TYPES, AUTO_APPROVE_TOOLS

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------
# Tables de correspondance résultat → (step_type, tool)
# ---------------------------------------------------------

# Clés cherchées directement dans data (nécessitent success=True)
_RESULT_KEY_MAP: tuple[tuple[str, str, str], ...] = (
    ("matches", "search", "search_in_files"),
    ("files", "list", "list_files"),
    ("content", "read", "read_file"),
)

# Clés cherchées dans data["output"] (pas de condition success)
_OUTPUT_KEY_MAP: tuple[tuple[str, str, str], ...] = (
    ("total_files", "edit", "summarize_project"),
    ("dependencies", "edit", "analyze_dependencies"),
    ("architecture", "edit", "generate_architecture"),
    ("structure", "edit", "generate_architecture"),
)


# ---------------------------------------------------------
# Détecteurs (chacun retourne tuple[str, str] | None)
# ---------------------------------------------------------

def _from_last_step(last_step: Any) -> tuple[str, str] | None:
    """Détecte le step depuis ctx.last_step."""
    if not isinstance(last_step, dict):
        return None

    step_type = last_step.get("type", "unknown")
    tool_name = last_step.get("tool", "")

    if step_type in AUTO_APPROVE_STEP_TYPES:
        return step_type, tool_name
    if tool_name in AUTO_APPROVE_TOOLS:
        return step_type, tool_name

    # On a un last_step valide mais pas auto-approuvable :
    # on garde les infos et on laisse les autres détecteurs décider
    if step_type != "unknown" or tool_name:
        return step_type, tool_name

    return None


def _match_result_key(data: dict[str, Any]) -> tuple[str, str] | None:
    """Cherche une clé connue dans data (avec success=True requis)."""
    if data.get("success") is not True:
        return None

    for key, step_type, tool_name in _RESULT_KEY_MAP:
        if key in data:
            return step_type, tool_name

    return None


def _match_output_key(output: dict[str, Any]) -> tuple[str, str] | None:
    """Cherche une clé connue dans data["output"]."""
    for key, step_type, tool_name in _OUTPUT_KEY_MAP:
        if key in output:
            return step_type, tool_name

    return None


def _from_parsed_result(data: dict[str, Any]) -> tuple[str, str] | None:
    """Détecte le step depuis un last_result déjà parsé en dict."""
    output = data.get("output", {})
    if not isinstance(output, dict):
        output = {}

    return _match_result_key(data) or _match_output_key(output)


def _from_last_result(last_result: Any) -> tuple[str, str] | None:
    """Détecte le step depuis ctx.last_result (JSON string)."""
    if not isinstance(last_result, str):
        return None

    try:
        data = json.loads(last_result)
    except (json.JSONDecodeError, TypeError):
        return None

    if not isinstance(data, dict):
        return None

    return _from_parsed_result(data)


def _from_user_input(user_input: Any) -> tuple[str, str] | None:
    """Détecte le step depuis ctx.user_input."""
    if not isinstance(user_input, str):
        return None

    lower = user_input.lower()

    if "search" in lower or "find" in lower:
        return "search", "search_in_files"
    if "list" in lower or "show" in lower:
        return "list", "list_files"
    if "read" in lower:
        return "read", "read_file"

    return None


def _from_metadata(metadata: Any) -> tuple[str, str] | None:
    """Détecte le step depuis ctx.metadata.last_tool."""
    if not isinstance(metadata, dict):
        return None

    last_tool = metadata.get("last_tool", "")

    if last_tool == "search_in_files":
        return "search", last_tool
    if last_tool == "list_files":
        return "list", last_tool
    if last_tool == "read_file":
        return "read", last_tool

    return None


# ---------------------------------------------------------
# Orchestrateur
# ---------------------------------------------------------

_DETECTORS = (
    ("last_step", lambda ctx: _from_last_step(getattr(ctx, "last_step", None))),
    ("last_result", lambda ctx: _from_last_result(getattr(ctx, "last_result", ""))),
    ("user_input", lambda ctx: _from_user_input(getattr(ctx, "user_input", ""))),
    ("metadata", lambda ctx: _from_metadata(getattr(ctx, "metadata", {}))),
)


def get_step_info(ctx: Any) -> tuple[str, str]:
    """
    Récupère le type de step et le tool depuis le contexte.

    Sources (dans l'ordre) :
        1. ctx.last_step (défini par executor)
        2. ctx.last_result (résultat JSON)
        3. ctx.user_input (déduction)
        4. ctx.metadata (fallback)
    """
    for source_name, detector in _DETECTORS:
        try:
            result = detector(ctx)
        except Exception as exc:
            logger.debug(
                "🔧 [REVIEWER] step_info detector %s failed: %s",
                source_name,
                exc,
            )
            continue

        if result is not None:
            return result

    return "unknown", ""


# compat tests (import privé possible)
__all__ = [
    "get_step_info",
    "_from_last_step",
    "_from_parsed_result",
    "_from_last_result",
    "_from_user_input",
    "_from_metadata",
]
