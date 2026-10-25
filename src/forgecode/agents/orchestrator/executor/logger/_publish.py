# agents/orchestrator/executor/logger/_publish.py

"""Bus publishing + safe logging utilities for the executor."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from forgecode.prompts import get_prompt_path
from forgecode.core.logger import LoggerManager
from forgecode.utils.templates.engine import TemplateEngine

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# TEMPLATE ENGINE
# ---------------------------------------------------------------------------

tpl = TemplateEngine(
    base_paths=[
        str(get_prompt_path("autonomous")),
        str(get_prompt_path("global")),
    ],
)


# ---------------------------------------------------------------------------
# PUBLISH
# ---------------------------------------------------------------------------


def _publish(
    bus: "AgentEventBus | None",
    kind_name: str,
    agent: str,
    data: dict,
) -> None:
    """Publish an event on the bus if provided (non-blocking).

    Never raises: a failing publish must not break the executor.

    Args:
        bus: Optional AgentEventBus instance.
        kind_name: EventKind value (e.g. "step_started").
        agent: Source agent name (e.g. "Executor", "PatchPipeline").
        data: Event payload (dict).
    """
    if bus is None:
        logger.warning(
            "🚨 [EXECUTOR] _publish called with bus=None (kind=%s, agent=%s)",
            kind_name, agent,
        )
        return
    logger.info(
        "🔍 [EXECUTOR] Publishing %s from %s (bus=%r)",
        kind_name, agent, bus,
    )

    try:
        from forgecode.agents.orchestrator.events.bus import (
            AgentEvent,
            EventKind,
        )
        kind = EventKind(kind_name)
        bus.publish_nowait(AgentEvent(kind=kind, agent=agent, data=data))
    except Exception:  # noqa: BLE001
        logger.debug(
            "🔍 [EXECUTOR] Event publish failed (non-fatal)",
            exc_info=True,
        )


# ---------------------------------------------------------------------------
# SAFE LOG / JSON
# ---------------------------------------------------------------------------


def safe_log(template_name: str, fallback: str, **kwargs: Any) -> None:
    """Render a template and log it, or fall back to ``fallback``.

    Args:
        template_name: Template name (e.g. "EXECUTOR_START").
        fallback: Fallback message if the template fails.
        **kwargs: Template variables.
    """
    try:
        msg = tpl.render(template_name, **kwargs)
    except Exception:
        logger.exception(
            "💥 [EXECUTOR] Failed to render log template '%s'",
            template_name,
        )
        logger.info(f'🔍 {fallback}')
        return
    if not msg or msg.startswith("[TEMPLATE NOT FOUND"):
        logger.info(f'🔍 {fallback}')
        return
    logger.info(f'🔍 {msg}')


def safe_json_dump(value: Any) -> str:
    """Serialize a value to JSON with a repr fallback.

    Args:
        value: Any value to serialize.

    Returns:
        A JSON string, or ``repr(value)`` on failure.
    """
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        return repr(value)
