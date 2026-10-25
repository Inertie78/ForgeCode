# agents/orchestrator/executor/logger/_publish.py

"""Bus publishing + safe logging utilities for the executor.

Design contract:
    - ``_publish`` never raises: a failing publish must not break the
      executor, and a ``None`` bus is **not** an anomaly. It means the
      caller runs in a context without event publication (unit tests,
      sub-agents, dry runs). Such calls are logged at ``debug`` level so
      that legitimate test output isn't polluted by warnings.
    - ``safe_log`` and ``safe_json_dump`` are best-effort: they degrade
      to a plain fallback when the template engine or JSON serialization
      fails, so the caller never has to handle logging errors.
"""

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
    A ``None`` bus is not an anomaly — it means the caller runs in a
    context without event publication (unit tests, sub-agents). It is
    logged at debug level, not warning, to avoid polluting test output
    and to keep the executor silent when running without a bus.

    Args:
        bus: Optional AgentEventBus instance. ``None`` means "no
            publication" — this is a valid state, not an error.
        kind_name: EventKind value (e.g. ``"step_started"``). Converted
            to ``EventKind`` lazily, inside the try block, so a typo in
            ``kind_name`` degrades to a debug log rather than a crash.
        agent: Source agent name (e.g. ``"Executor"``, ``"PatchPipeline"``).
        data: Event payload (dict). Must be JSON-serializable if you
            want it to reach subscribers intact; otherwise the bus'
            consumer may drop it, but ``_publish`` itself won't raise.
    """
    if bus is None:
        logger.debug(
            "🔍 [EXECUTOR] _publish skipped (bus=None, kind=%s, agent=%s)",
            kind_name,
            agent,
        )
        return

    logger.debug(
        "🔍 [EXECUTOR] Publishing %s from %s",
        kind_name,
        agent,
    )

    try:
        from forgecode.agents.orchestrator.events.bus import (
            AgentEvent,
            EventKind,
        )
        kind = EventKind(kind_name)
        bus.publish_nowait(AgentEvent(kind=kind, agent=agent, data=data))
    except Exception:  # noqa: BLE001 — a failing publish must not break the executor
        logger.debug(
            "🔍 [EXECUTOR] Event publish failed (non-fatal)",
            exc_info=True,
        )


# ---------------------------------------------------------------------------
# SAFE LOG / JSON
# ---------------------------------------------------------------------------


def safe_log(template_name: str, fallback: str, **kwargs: Any) -> None:
    """Render a template and log it, or fall back to ``fallback``.

    The template engine may be misconfigured, the template may be
    missing, or a variable may be invalid — in all cases, we log the
    fallback message rather than propagate the error. This keeps the
    executor's logging path purely best-effort.

    Args:
        template_name: Template name (e.g. ``"EXECUTOR_START"``).
        fallback: Fallback message if the template fails or is missing.
        **kwargs: Template variables.
    """
    try:
        msg = tpl.render(template_name, **kwargs)
    except Exception:  # noqa: BLE001 — logging must never crash
        logger.exception(
            "💥 [EXECUTOR] Failed to render log template '%s'",
            template_name,
        )
        logger.info("🔍 %s", fallback)
        return

    if not msg or msg.startswith("[TEMPLATE NOT FOUND"):
        logger.info("🔍 %s", fallback)
        return

    logger.info("🔍 %s", msg)


def safe_json_dump(value: Any) -> str:
    """Serialize a value to JSON with a ``repr`` fallback.

    Used for debug logs where the value may contain objects (dataclasses,
    paths, exceptions) that are not JSON-serializable. The fallback keeps
    the log line useful without raising.

    Args:
        value: Any value to serialize.

    Returns:
        A JSON string on success, or ``repr(value)`` on failure.
    """
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except Exception:  # noqa: BLE001 — logging must never crash
        return repr(value)
