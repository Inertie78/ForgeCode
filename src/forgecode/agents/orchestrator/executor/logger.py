# agents/orchestrator/executor/logger.py

"""
Helpers de logging pour l'executor.

Chaque fonction de log accepte un paramètre optionnel `bus`
pour publier des événements sur l'AgentEventBus.
"""

from __future__ import annotations

import json
import re as _re
from typing import TYPE_CHECKING, Any

from forgecode.prompts import get_prompt_path
from forgecode.core.logger import LoggerManager
from forgecode.utils.templates.engine import TemplateEngine

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus

_MAX_RESULT_LOG_CHARS: int = 1000
_MAX_RESULT_PREVIEW_CHARS: int = 500

# Regex pour extraire un path depuis output/message/preview
_PATH_OUTPUT_PATTERN = _re.compile(
    r'(?:File written|path|written)[:\s]+([^\s,]+\.\w+)',
    _re.IGNORECASE,
)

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
# HELPERS INTERNES
# ---------------------------------------------------------------------------

def _publish(
    bus: "AgentEventBus | None",
    kind_name: str,
    agent: str,
    data: dict,
) -> None:
    """Publie un event si bus est fourni. Non-bloquant."""
    if bus is None:
        return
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

def _extract_path_from_dict(d: dict) -> str | None:
    """Extrait path d'un dict (path, data.path, metadata.path, output/message)."""
    path = d.get("path")
    if path:
        return str(path)

    data = d.get("data")
    if isinstance(data, dict) and data.get("path"):
        return str(data["path"])

    metadata = d.get("metadata")
    if isinstance(metadata, dict) and metadata.get("path"):
        return str(metadata["path"])

    for key in ("output", "message"):
        text = str(d.get(key, "") or "")
        m = _PATH_OUTPUT_PATTERN.search(text)
        if m:
            return m.group(1)
    return None

def _extract_path_from_object(obj: Any) -> str | None:
    """Extrait path d'un objet (attributs path, data.path, metadata.path, output)."""
    path_attr = getattr(obj, "path", None)
    if path_attr:
        return str(path_attr)

    data_attr = getattr(obj, "data", None)
    if isinstance(data_attr, dict) and data_attr.get("path"):
        return str(data_attr["path"])

    metadata_attr = getattr(obj, "metadata", None)
    if isinstance(metadata_attr, dict) and metadata_attr.get("path"):
        return str(metadata_attr["path"])

    for attr in ("output", "message"):
        text = str(getattr(obj, attr, "") or "")
        m = _PATH_OUTPUT_PATTERN.search(text)
        if m:
            return m.group(1)
    return None

def _extract_path_from_result(result: Any) -> str | None:
    """Extrait path d'un résultat (string JSON, dict, ou objet)."""
    if result is None:
        return None

    if isinstance(result, str):
        try:
            parsed = json.loads(result)
        except (ValueError, TypeError):
            return None
        return _extract_path_from_result(parsed)

    if isinstance(result, dict):
        return _extract_path_from_dict(result)

    return _extract_path_from_object(result)

# ---------------------------------------------------------------------------
# SAFE LOG / JSON
# ---------------------------------------------------------------------------

def safe_log(template_name: str, fallback: str, **kwargs: Any) -> None:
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
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        return repr(value)

# ---------------------------------------------------------------------------
# LOG HELPERS
# ---------------------------------------------------------------------------

def log_start(
    count: int,
    plan: Any,
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log le démarrage d'un plan et publie PLAN_STARTED."""
    logger.info(f"🔍 [EXECUTOR] Starting execution with {count} steps")
    logger.debug(
        "🔧 [EXECUTOR] Full plan received: %s",
        safe_json_dump(plan)[:500],
    )
    safe_log(
        "EXECUTOR_START",
        f"Executing plan with {count} steps",
        COUNT=count,
    )
    _publish(bus, "plan_started", "Executor", {"count": count})

def log_step(
    step_type: str,
    tool_name: str | None,
    step: Any,
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log une étape et publie STEP_STARTED + TOOL_INVOKED."""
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
    """Log le résultat d'un step en debug (tronqué si trop long)."""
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

def _resolve_path(step_type: str, result: Any, step: dict | None, preview: str) -> str:
    """
    Résout le `path` d'un edit (3 priorités).

    Priorité 1 : path du result (string JSON, dict, objet)
    Priorité 2 : step["path"] (toujours présent pour edit/write_file)
    Priorité 3 : regex sur le preview (fallback)
    """
    path = _extract_path_from_result(result)
    if not path and isinstance(step, dict):
        step_path = step.get("path")
        if step_path:
            path = str(step_path)
    if not path:
        m = _PATH_OUTPUT_PATTERN.search(preview)
        if m:
            path = m.group(1)
    return path or ""

def log_step_result(
    step_type: str,
    result: Any,
    bus: "AgentEventBus | None" = None,
    success: bool = True,
    step: dict | None = None,
) -> None:
    """
    Log le résultat d'une étape et publie :
        - STEP_COMPLETED / STEP_FAILED
        - PATCH_APPLIED (si edit réussi)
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
        _publish(bus, "patch_applied", "PatchPipeline", {
            "step_type": step_type,
            "path": path,
            "success": True,
            "result_preview": preview,
        })

def log_review_rejected(bus: "AgentEventBus | None" = None) -> None:
    """Log un rejet de review."""
    logger.warning("⚠️ [EXECUTOR] Review rejected ⚠️ → invoking DebuggerAgent")
    safe_log(
        "EXECUTOR_REVIEW_REJECTED",
        "[Executor] Review rejected, invoking DebuggerAgent",
    )
    _publish(bus, "review_rejected", "Executor", {})


def log_test_failed(bus: "AgentEventBus | None" = None) -> None:
    """Log un échec de test."""
    logger.warning("⚠️ [EXECUTOR] Test failed ⚠️ → invoking DebuggerAgent")
    safe_log(
        "EXECUTOR_TEST_FAILED",
        "[Executor] Tests failed, invoking DebuggerAgent",
    )
    _publish(bus, "test_failed", "Executor", {})


def log_finish(bus: "AgentEventBus | None" = None) -> None:
    """Log la fin du plan et publie PLAN_COMPLETED (finish)."""
    logger.info("🔍 [EXECUTOR] Finish step reached")
    safe_log(
        "EXECUTOR_FINISH",
        "Plan finished via 'finish' step",
    )
    _publish(bus, "plan_completed", "Executor", {"reason": "finish"})


def log_complete(
    result: Any,
    meta: dict[str, Any],
    bus: "AgentEventBus | None" = None,
) -> None:
    """Log la fin de l'exécution et publie PLAN_COMPLETED (complete)."""
    logger.info("🔍 [EXECUTOR] Plan execution completed")
    logger.debug(
        "🔧 [EXECUTOR] Final result: %s",
        safe_json_dump(result),
    )
    logger.debug(
        "🔧 [EXECUTOR] Final metadata: %s",
        safe_json_dump(meta),
    )
    safe_log(
        "EXECUTOR_COMPLETE",
        "Plan execution completed",
    )
    _publish(bus, "plan_completed", "Executor", {"reason": "complete"})
