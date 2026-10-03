# agents/orchestrator/handlers/test/context_updater.py

"""
Mise à jour du contexte et des métadonnées après exécution.

Responsabilité unique : mettre à jour meta et ctx selon
le résultat du tool.
"""

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import ToolResult

from .constants import (
    CTX_LAST_ERROR_KEY,
    CTX_TEST_OUTPUT_KEY,
    META_TEST_RESULT_KEY,
    META_TIMELINE_KEY,
    TIMELINE_TOOL_EXECUTED,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def update_after_execution(
    ctx: Any,
    meta: dict[str, Any],
    result: Any,
) -> None:
    """
    Met à jour les métadonnées et le contexte après exécution.

    Args:
        ctx: Contexte
        meta: Métadonnées
        result: Résultat brut du tool
    """
    _update_meta(meta, result)

    if ctx is not None:
        _update_context(ctx, result)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _update_meta(
    meta: dict[str, Any],
    result: Any,
) -> None:
    """Ajoute la timeline et le test_result."""
    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_TOOL_EXECUTED
    )

    meta[META_TEST_RESULT_KEY] = result


def _update_context(
    ctx: Any,
    result: Any,
) -> None:
    """Met à jour ctx.metadata selon le type de résultat."""
    if not hasattr(ctx, "metadata"):
        return

    if isinstance(result, ToolResult):
        _update_from_tool_result(ctx, result)
    elif isinstance(result, dict):
        _update_from_dict(ctx, result)


def _update_from_tool_result(
    ctx: Any,
    result: ToolResult,
) -> None:
    """Met à jour ctx depuis un ToolResult."""
    if result.output is not None:
        ctx.metadata[CTX_TEST_OUTPUT_KEY] = result.output

    if result.error:
        ctx.metadata[CTX_LAST_ERROR_KEY] = result.error


def _update_from_dict(
    ctx: Any,
    result: dict[str, Any],
) -> None:
    """Met à jour ctx depuis un dict."""
    output = result.get("output")

    if output is not None:
        ctx.metadata[CTX_TEST_OUTPUT_KEY] = output

    error = result.get("error")

    if error:
        ctx.metadata[CTX_LAST_ERROR_KEY] = error
