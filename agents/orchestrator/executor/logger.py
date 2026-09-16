# agents/orchestrator/executor/logger.py

"""
Helpers de logging pour l'executor.

Responsabilité unique : fournir des fonctions de log
robustes qui ne font jamais échouer l'exécution.
"""

from __future__ import annotations

import json
from typing import Any

from core.logger import LoggerManager
from utils.templates.engine import TemplateEngine

# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# TEMPLATE ENGINE
# ---------------------------------------------------------------------------

tpl = TemplateEngine(
    base_paths=[
        "prompts/autonomous",
        "prompts/react",
        "prompts/global",
    ],
)


# ---------------------------------------------------------------------------
# SAFE LOG
# ---------------------------------------------------------------------------

def safe_log(
    template_name: str,
    fallback: str,
    **kwargs: Any,
) -> None:
    """
    Écrit un message depuis un template.

    Si le template est introuvable ou provoque une erreur,
    le message fallback est utilisé.

    Le logging ne doit jamais faire échouer l'exécution du plan.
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


# ---------------------------------------------------------------------------
# SAFE JSON
# ---------------------------------------------------------------------------

def safe_json_dump(value: Any) -> str:
    """
    Sérialise une valeur en JSON, avec fallback sur repr.
    """
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            default=str,
        )
    except Exception:
        return repr(value)


# ---------------------------------------------------------------------------
# LOG HELPERS
# ---------------------------------------------------------------------------

def log_start(count: int, plan: Any) -> None:
    """Log le démarrage d'un plan."""
    logger.info(
        f"🔍 [EXECUTOR] Starting execution with {count} steps"
    )

    logger.debug(
        "🔧 [EXECUTOR] Full plan received: "
        f"🔧 {safe_json_dump(plan)}"
    )

    safe_log(
        "EXECUTOR_START",
        f"Executing plan with {count} steps",
        COUNT=count,
    )


def log_step(
    step_type: str,
    tool_name: str | None,
    step: Any,
) -> None:
    """Log une étape."""
    logger.info(
        "🔍 [EXECUTOR] Running step: "
        f"type={step_type}, "
        f"tool={tool_name or '-'}"
    )

    logger.debug(
        "🔧 [EXECUTOR] Step content: "
        f"🔧 {safe_json_dump(step)}"
    )

    safe_log(
        "EXECUTOR_STEP",
        (
            "[Executor] "
            f"Step type={step_type}, "
            f"tool={tool_name or '-'}"
        ),
        TYPE=step_type,
        TOOL=tool_name or "-",
    )


def log_step_result(
    step_type: str,
    result: Any,
) -> None:
    """Log le résultat d'une étape."""
    logger.debug(
        "🔧 [EXECUTOR] Result of step '%s': %s",
        step_type,
        safe_json_dump(result),
    )


def log_review_rejected() -> None:
    """Log un rejet de review."""
    logger.warning(
        "⚠️ [EXECUTOR] Review rejected "
        "⚠️ → invoking DebuggerAgent"
    )

    safe_log(
        "EXECUTOR_REVIEW_REJECTED",
        (
            "[Executor] Review rejected, "
            "invoking DebuggerAgent"
        ),
    )


def log_test_failed() -> None:
    """Log un échec de test."""
    logger.warning(
        "⚠️ [EXECUTOR] Test failed "
        "⚠️ → invoking DebuggerAgent"
    )

    safe_log(
        "EXECUTOR_TEST_FAILED",
        (
            "[Executor] Tests failed, "
            "invoking DebuggerAgent"
        ),
    )


def log_finish() -> None:
    """Log la fin du plan."""
    logger.info("🔍 [EXECUTOR] Finish step reached")

    safe_log(
        "EXECUTOR_FINISH",
        "Plan finished via 'finish' step",
    )


def log_complete(
    result: Any,
    meta: dict[str, Any],
) -> None:
    """Log la fin de l'exécution."""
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
