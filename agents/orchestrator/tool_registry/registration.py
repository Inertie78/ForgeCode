# agents/orchestrator/tool_registry/registration.py

"""Validation et stockage d'un tool dans le registry."""
from __future__ import annotations

from typing import Any

from forgecode.core.exceptions import ToolExecutionError
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


def register_tool(registry: Any, tool: Any) -> None:
    """Valide et enregistre un tool."""
    if tool is None:
        raise TypeError("Cannot register None as a tool.")

    name = getattr(tool, "name", None)
    description = getattr(tool, "description", "")

    valid_name = _validate_name(tool, name)
    _validate_run(tool, valid_name)
    _inject_context(tool, valid_name, registry.context)
    _store(registry, valid_name, description, tool)


def _validate_name(tool: Any, name: Any) -> str:
    if not isinstance(name, str) or not name.strip():
        raise TypeError(
            f"Invalid tool: missing valid 'name'. Received: {type(tool).__name__}"
        )
    return name


def _validate_run(tool: Any, name: str) -> None:
    run_method = getattr(tool, "run", None)
    if not callable(run_method):
        raise TypeError(f"Invalid tool '{name}': missing callable 'run' method.")


def _inject_context(tool: Any, name: str, context: Any) -> None:
    try:
        tool.context = context
    except (AttributeError, TypeError) as exc:
        raise ToolExecutionError(
            f"Cannot inject context into tool '{name}': {exc}"
        ) from exc


def _store(registry: Any, name: str, description: str, tool: Any) -> None:
    if name in registry.tools:
        logger.warning("⚠️ [ToolRegistry] Replacing existing tool: %s", name)

    registry.tools[name] = tool
    logger.debug("🔍 [ToolRegistry] Registered tool: %s - %s", name, description)
