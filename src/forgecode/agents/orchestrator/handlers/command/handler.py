# agents/orchestrator/handlers/command/handler.py

"""
Handler COMMAND - Orchestrateur principal.

Ce module orchestre les 6 étapes du handler :
    1. Validation du tool_name
    2. Extraction des arguments
    3. Configuration (defaults + filtrage)
    4. Validation des requis
    5. Récupération du tool
    6. Exécution
"""

from __future__ import annotations

from typing import Any

from forgecode.agents.core.base_agent import AgentContext

from .args_configurator import configure_args
from .args_extractor import extract_command_args
from .args_validator import validate_required_args
from .constants import (
    META_TIMELINE_KEY,
    TIMELINE_TOOL_ERROR_TEMPLATE,
    TIMELINE_TOOL_EXECUTED_TEMPLATE,
    TIMELINE_TOOL_NOT_FOUND_TEMPLATE,
)
from .errors import (
    ERROR_MISSING_TOOL,
    ERROR_TYPE_MISSING_TOOL,
    ERROR_TYPE_TOOL_NOT_CALLABLE,
    ERROR_TYPE_TOOL_NOT_FOUND,
)
from .executor import execute_command_tool
from .tool_provider import get_command_tool


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_command(
    orch: Any,
    ctx: AgentContext,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> Any:
    """
    Handler générique pour l'exécution de commandes/tools.

    Supporte :
        - run_command : Exécute des commandes shell
        - run_tests   : Exécute pytest avec rapport JUnit
    """
    # 1. Valider le tool_name
    tool_name = step.get("tool")

    if not tool_name:
        return _missing_tool_error()

    # 2. Extraire les arguments
    args = extract_command_args(step)

    # 3. Configurer les arguments
    args = configure_args(tool_name, step, args)

    # 4. Valider les requis
    validation_error = validate_required_args(tool_name, args)

    if validation_error:
        return _validation_error(validation_error)

    # 5. Récupérer le tool
    tool = get_command_tool(orch, tool_name)

    if tool is None:
        _log_tool_not_found(meta, tool_name)
        return _tool_not_found_error(tool_name)

    # 6. Exécuter
    return await _run_tool(orch, tool, tool_name, args, meta)


# ---------------------------------------------------------------------------
# ERROR BUILDERS
# ---------------------------------------------------------------------------

def _missing_tool_error() -> dict[str, Any]:
    """Erreur : tool manquant."""
    return {
        "success": False,
        "error": ERROR_MISSING_TOOL,
        "error_type": ERROR_TYPE_MISSING_TOOL,
    }


def _validation_error(
    message: str,
) -> dict[str, Any]:
    """Erreur : validation des args."""
    return {
        "success": False,
        "error": message,
    }


def _tool_not_found_error(
    tool_name: str,
) -> dict[str, Any]:
    """Erreur : tool introuvable."""
    return {
        "success": False,
        "error": f"Tool not found: {tool_name}",
        "error_type": ERROR_TYPE_TOOL_NOT_FOUND,
    }


def _tool_not_callable_error(
    tool_name: str,
) -> dict[str, Any]:
    """Erreur : tool non callable."""
    return {
        "success": False,
        "error": f"Tool '{tool_name}' has no callable run method",
        "error_type": ERROR_TYPE_TOOL_NOT_CALLABLE,
    }


# ---------------------------------------------------------------------------
# EXECUTION
# ---------------------------------------------------------------------------

async def _run_tool(
    orch: Any,
    tool: Any,
    tool_name: str,
    args: dict[str, Any],
    meta: dict[str, Any],
) -> Any:
    """Exécute le tool et gère les logs."""
    _log_debug(orch, tool_name, args)

    result = await execute_command_tool(orch, tool, args)

    _log_success_or_error(meta, tool_name, result)

    return result


# ---------------------------------------------------------------------------
# LOGGING
# ---------------------------------------------------------------------------

def _log_debug(
    orch: Any,
    tool_name: str,
    args: dict[str, Any],
) -> None:
    """Log de débogage."""
    logger = getattr(orch, "logger", None)

    if logger is None:
        return

    logger.debug(
        f"🔧 [Command] tool={tool_name}, "
        f"args_keys={list(args.keys())}, "
        f"args={args}"
    )


def _log_tool_not_found(
    meta: dict[str, Any],
    tool_name: str,
) -> None:
    """Log : tool introuvable."""
    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_TOOL_NOT_FOUND_TEMPLATE.format(
            tool_name=tool_name,
        )
    )


def _log_success_or_error(
    meta: dict[str, Any],
    tool_name: str,
    result: Any,
) -> None:
    """Log : succès ou erreur."""
    if _is_error_result(result):
        _log_tool_error(meta, tool_name, result)
    else:
        _log_tool_executed(meta, tool_name)


def _log_tool_executed(
    meta: dict[str, Any],
    tool_name: str,
) -> None:
    """Log : tool exécuté."""
    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_TOOL_EXECUTED_TEMPLATE.format(
            tool_name=tool_name,
        )
    )


def _log_tool_error(
    meta: dict[str, Any],
    tool_name: str,
    result: Any,
) -> None:
    """Log : tool erreur."""
    error_msg = _extract_error_message(result)

    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_TOOL_ERROR_TEMPLATE.format(
            tool_name=tool_name,
            error=error_msg,
        )
    )


# ---------------------------------------------------------------------------
# RESULT HELPERS
# ---------------------------------------------------------------------------

def _is_error_result(result: Any) -> bool:
    """Détecte si un résultat est une erreur."""
    if isinstance(result, dict):
        return result.get("success") is False or bool(result.get("error"))

    success = getattr(result, "success", None)

    if success is False:
        return True

    error = getattr(result, "error", None)

    return bool(error)


def _extract_error_message(result: Any) -> str:
    """Extrait le message d'erreur."""
    if isinstance(result, dict):
        return str(result.get("error", "Unknown error"))

    error = getattr(result, "error", None)

    if error:
        return str(error)

    return "Unknown error"
