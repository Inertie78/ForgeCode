# agents/specialized/reviewer/auto_approve.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import AUTO_APPROVE_STEP_TYPES, AUTO_APPROVE_TOOLS
from .signals import detect_auto_approve_signal
from .step_info import get_step_info

logger = LoggerManager.get_logger(__name__)


def _check_result_signals(ctx: Any) -> str | None:
    """Cherche un signal dans last_result."""
    last_result = getattr(ctx, "last_result", "")
    return detect_auto_approve_signal(last_result)


def _check_step_or_tool(ctx: Any) -> str | None:
    """Cherche un signal via le type de step ou le tool."""
    step_type, tool_name = get_step_info(ctx)

    if step_type in AUTO_APPROVE_STEP_TYPES:
        return f"Auto-approving by step type: {step_type}"

    if tool_name in AUTO_APPROVE_TOOLS:
        return f"Auto-approving by tool: {tool_name}"

    return None


def should_auto_approve(ctx: Any) -> bool:
    """
    Détermine si une étape doit être automatiquement approuvée.

    Critères (dans l'ordre) :
        1. Signaux dans last_result (patch accepté, delete, project tools...)
        2. Type de step dans AUTO_APPROVE_STEP_TYPES
        3. Tool dans AUTO_APPROVE_TOOLS
    """
    reason = _check_result_signals(ctx)
    if reason:
        logger.debug("🔧 [REVIEWER] %s", reason)
        return True

    reason = _check_step_or_tool(ctx)
    if reason:
        logger.debug("🔧 [REVIEWER] %s", reason)
        return True

    return False
