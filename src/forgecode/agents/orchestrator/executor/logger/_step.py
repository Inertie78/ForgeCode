# agents/orchestrator/executor/logger/_step.py

"""Step lifecycle logging (start, result)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from forgecode.core.logger import LoggerManager

from ._path import _extract_diff_from_result, _resolve_path
from ._publish import _publish, safe_json_dump, safe_log

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus

_MAX_RESULT_LOG_CHARS: int = 1000
_MAX_RESULT_PREVIEW_CHARS: int = 500

logger = LoggerManager.get_logger(__name__)


def log_step(
    step_type: str,
    tool_name: str | None,
    step: Any,
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log a step start and publish STEP_STARTED + TOOL_INVOKED.

    Args:
        step_type: Step type (e.g. "edit", "review").
        tool_name: Tool name, or None for control steps.
        step: The step dict.
        bus: Optional AgentEventBus.
    """
    logger.info(
        "🔍 [EXECUTOR] Running step: "
        f"type={step_type}, tool={tool_name or '-'}"
    )
    logger.debug(
        "🔧 [EXECUTOR] Step content: 🔧 %s",
        safe_json_dump(step),
    )
    safe_log(
        "EXECUTOR_STEP",
        f"[Executor] Step type={step_type}, tool={tool_name or '-'}",
        TYPE=step_type,
        TOOL=tool_name or "-",
    )

    _publish(
        bus, "step_started", "Executor",
        {"step_type": step_type, "tool": tool_name or "-"},
    )

    if tool_name and tool_name != "-":
        path = None
        if isinstance(step, dict):
            path = step.get("path")
        _publish(
            bus, "tool_invoked", "Executor",
            {"tool": tool_name, "step_type": step_type, "path": path or ""},
        )


def _log_result_debug(step_type: str, result: Any, serialized: str) -> None:
    """Log the step result in debug mode (truncated if too long).

    Args:
        step_type: Step type.
        result: Step result.
        serialized: JSON-serialized result.
    """
    if len(serialized) > _MAX_RESULT_LOG_CHARS:
        logger.debug(
            "🔧 [EXECUTOR] Result of step '%s': %s... (truncated, %d chars total)",
            step_type,
            serialized[:_MAX_RESULT_LOG_CHARS],
            len(serialized),
        )
    else:
        logger.debug(
            "🔧 [EXECUTOR] Result of step '%s': %s",
            step_type,
            serialized,
        )


def log_step_result(
    step_type: str,
    result: Any,
    bus: "AgentEventBus | None" = None,
    success: bool = True,
    step: dict | None = None,
) -> None:
    """Log a step result and publish STEP_COMPLETED/FAILED + PATCH_APPLIED.

    Args:
        step_type: Step type.
        result: Step result (dict, JSON string, or object).
        bus: Optional AgentEventBus.
        success: True if the step succeeded.
        step: The step dict (used to fall back on ``step["path"]``).
    """
    serialized = safe_json_dump(result)
    _log_result_debug(step_type, result, serialized)

    preview = serialized[:_MAX_RESULT_PREVIEW_CHARS]

    kind = "step_completed" if success else "step_failed"
    _publish(bus, kind, "Executor", {
        "step_type": step_type,
        "result_preview": preview,
        "success": success,
    })

    if success and step_type in (
        "edit", "write_file", "generate_patch_from_instructions",
    ):
        path = _resolve_path(step_type, result, step, preview)
        diff = _extract_diff_from_result(result)
        _publish(bus, "patch_applied", "PatchPipeline", {
            "step_type": step_type,
            "path": path,
            "diff": diff or "",
            "success": True,
            "result_preview": preview,
        })
