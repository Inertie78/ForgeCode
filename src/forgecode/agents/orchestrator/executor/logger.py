# agents/orchestrator/executor/logger.py

"""
Helpers de logging pour l'executor.

Responsabilité unique : fournir des fonctions de log
robustes qui ne font jamais échouer l'exécution.
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.prompts import get_prompt_path
from forgecode.core.logger import LoggerManager
from forgecode.utils.templates.engine import TemplateEngine

# Nombre max de caractères loggés pour un résultat de step.
# Au-delà, on tronque pour éviter de saturer les logs (list_files, etc.)
_MAX_RESULT_LOG_CHARS: int = 1000

# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# TEMPLATE ENGINE
# ---------------------------------------------------------------------------

tpl = TemplateEngine(
    base_paths=[
        str(get_prompt_path("autonomous")),
        str(get_prompt_path("react")),
        str(get_prompt_path("global")),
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
        "🔧 [EXECUTOR] Full plan received: %s",
        safe_json_dump(plan)[:500],   # ← tronqué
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
    """
    Log le résultat d'une étape.

    Tronque les résultats très longs (ex : list_files avec 500+ entrées)
    pour garder les logs lisibles. Le détail complet reste disponible
    dans le ToolResult en mémoire.
    """
    serialized = safe_json_dump(result)

    if len(serialized) > _MAX_RESULT_LOG_CHARS:
        logger.debug(
            "🔧 [EXECUTOR] Result of step '%s': %s... (truncated, %d chars total)",
            step_type,
            serialized[:_MAX_RESULT_LOG_CHARS],
            len(serialized),
        )
        return

    logger.debug(
        "🔧 [EXECUTOR] Result of step '%s': %s",
        step_type,
        serialized,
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
