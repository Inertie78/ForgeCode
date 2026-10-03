# agents/orchestrator/tool_registry/execution.py

"""Exécution d'un tool avec normalisation des erreurs."""
from __future__ import annotations

import inspect
from typing import Any

from forgecode.core.exceptions import ToolExecutionError
from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import ToolResult

from .normalization import normalize_result

logger = LoggerManager.get_logger(__name__)


async def execute_tool(
    registry: Any,
    name: str,
    **kwargs: Any,
) -> ToolResult:
    """Exécute un tool et normalise son résultat."""
    tool = registry.get(name)

    # DEBUG : le détail de chaque appel de tool est utile pour débugger,
    # mais trop verbeux pour les logs par défaut (500+ appels/run).
    logger.debug(
        "🔍 [ToolRegistry] Executing tool '%s' with args=%s", name, kwargs
    )

    try:
        raw = await _call_tool(name, tool, kwargs)
        result = normalize_result(name, raw)

        # DEBUG également : le résumé final est déjà loggé par le dispatcher.
        logger.debug(
            "🔍 [ToolRegistry] Tool '%s' completed: success=%s",
            name, result.success,
        )
        return result
    except ToolExecutionError:
        raise
    except Exception as exc:
        return _execution_error(name, exc)


async def _call_tool(name: str, tool: Any, kwargs: dict[str, Any]) -> Any:
    run_method = getattr(tool, "run", None)
    if not callable(run_method):
        raise ToolExecutionError(f"Tool '{name}' has no callable run method.")

    raw = run_method(**kwargs)
    if inspect.isawaitable(raw):
        return await raw
    return raw


def _execution_error(name: str, exc: Exception) -> ToolResult:
    # ERROR : on garde ce niveau car c'est une vraie erreur.
    logger.exception("💥 [ToolRegistry] Tool '%s' failed: %s", name, exc)
    return ToolResult(
        success=False,
        output=None,
        error=str(exc),
        metadata={"tool": name, "exception_type": type(exc).__name__},
    )
