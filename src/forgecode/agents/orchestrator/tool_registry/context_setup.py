# agents/orchestrator/tool_registry/context_setup.py

"""Initialisation du contexte partagé (registry, sandbox)."""
from __future__ import annotations

from typing import Any

from forgecode.core.exceptions import ToolExecutionError
from forgecode.core.logger import LoggerManager
from forgecode.sandbox.manager import SandboxManager

logger = LoggerManager.get_logger(__name__)


def initialize_context(registry: Any, context: Any) -> None:
    """Injecte le registry et initialise la sandbox si nécessaire."""
    if context is None:
        logger.warning(
            "⚠️ [ToolRegistry] No context provided. "
            "Tools requiring sandbox/context may fail at runtime."
        )
        return

    _inject_registry(registry, context)
    _initialize_sandbox(context)


def _inject_registry(registry: Any, context: Any) -> None:
    try:
        context.registry = registry
    except (AttributeError, TypeError) as exc:
        logger.warning(
            "⚠️ [ToolRegistry] Cannot inject registry into context: %s", exc
        )


def _initialize_sandbox(context: Any) -> None:
    workspace_root = getattr(context, "workspace_root", None)
    if workspace_root is None:
        logger.warning(
            "⚠️ [ToolRegistry] No workspace_root in context. "
            "Sandbox was not initialized."
        )
        return

    if getattr(context, "sandbox", None) is not None:
        logger.debug("🔍 [ToolRegistry] Existing sandbox reused.")
        return

    try:
        context.sandbox = SandboxManager(workspace_root)
        logger.debug("🔍 [ToolRegistry] Sandbox initialized: %s", workspace_root)
    except Exception as exc:
        logger.exception("💥 [ToolRegistry] Failed to initialize sandbox: %s", exc)
        raise ToolExecutionError(f"Failed to initialize sandbox: {exc}") from exc
