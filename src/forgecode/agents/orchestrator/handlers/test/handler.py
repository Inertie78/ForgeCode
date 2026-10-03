# agents/orchestrator/handlers/test/handler.py

"""
Handler TEST - Orchestrateur principal.

Ce module orchestre les 4 étapes :
    1. Récupération du tool
    2. Extraction des args
    3. Exécution
    4. Mise à jour contexte
"""

from __future__ import annotations

from typing import Any

from forgecode.agents.core.base_agent import AgentContext

from .args_extractor import extract_test_args
from .constants import (
    META_TIMELINE_KEY,
    TIMELINE_ORCH_UNAVAILABLE,
    TIMELINE_TOOL_UNAVAILABLE_TEMPLATE,
    TIMELINE_TOOLS_UNAVAILABLE,
)
from .context_updater import update_after_execution
from .executor import execute_test_tool
from .tool_provider import get_test_tool


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_test(
    orch: Any,
    ctx: AgentContext,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> Any:
    """
    Handler TEST.

    Responsabilité :
        1. récupérer le tool de test
        2. l'exécuter
        3. stocker son résultat
        4. retourner le résultat

    IMPORTANT :
        Le DebuggerAgent n'est PAS exécuté ici.
        C'est l'Executor qui décide, après réception du résultat,
        s'il faut invoquer le debugger.
    """
    # 1. Récupérer le tool
    provider_result = get_test_tool(orch, step)

    if provider_result.failed:
        _log_error_in_timeline(meta, provider_result)
        return provider_result.error

    # 2. Extraire les args
    kwargs = extract_test_args(step)

    # 3. Exécuter
    result = await execute_test_tool(provider_result.tool, kwargs)

    # 4. Mettre à jour le contexte
    update_after_execution(ctx, meta, result)

    return result


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _log_error_in_timeline(
    meta: dict[str, Any],
    provider_result: Any,
) -> None:
    """Ajoute l'erreur dans la timeline."""
    error_type = provider_result.error.get("error_type", "")

    message = _resolve_timeline_message(
        error_type,
        provider_result.tool_name,
    )

    meta.setdefault(META_TIMELINE_KEY, []).append(message)


def _resolve_timeline_message(
    error_type: str,
    tool_name: str,
) -> str:
    """Résout le message de timeline selon le type d'erreur."""
    if error_type == "orchestrator_unavailable":
        return TIMELINE_ORCH_UNAVAILABLE

    if error_type == "tools_unavailable":
        return TIMELINE_TOOLS_UNAVAILABLE

    if error_type == "tool_unavailable":
        return TIMELINE_TOOL_UNAVAILABLE_TEMPLATE.format(
            tool_name=tool_name,
        )

    return f"[Test] Error: {error_type}"
