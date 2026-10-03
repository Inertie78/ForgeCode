# agents/orchestrator/handlers/analysis/context_builder.py

"""
Préparation du contexte d'analyse.

Responsabilité unique : préparer le contexte pour
l'AnalysisAgent, et permettre sa restauration.
"""

from __future__ import annotations

from typing import Any

from forgecode.agents.core.base_agent import AgentContext

from .constants import (
    META_ANALYSIS_INPUT_KEY,
    META_ANALYSIS_STEP_KEY,
)
from .errors import ERROR_CONTEXT_UNAVAILABLE


# ---------------------------------------------------------------------------
# CONTEXT BUILDER
# ---------------------------------------------------------------------------

class AnalysisContext:
    """
    Contexte d'analyse avec restauration automatique.

    Usage:
        analysis_ctx = AnalysisContext(ctx, step)
        try:
            result = await agent.run(analysis_ctx.ctx)
        finally:
            analysis_ctx.restore()
    """

    def __init__(
        self,
        ctx: AgentContext,
        step: dict[str, Any],
        content: str,
    ) -> None:
        if ctx is None:
            raise RuntimeError(ERROR_CONTEXT_UNAVAILABLE)

        self._original_user_input: str = ctx.user_input
        self._ctx = ctx

        self._prepare_context(ctx, step, content)

    @property
    def ctx(self) -> AgentContext:
        """Le contexte préparé pour l'agent."""
        return self._ctx

    def restore(self) -> None:
        """Restaure le contexte original."""
        try:
            self._ctx.user_input = self._original_user_input
        except Exception:
            pass

    # ------------------------------------------------------------------
    # PRIVATE
    # ------------------------------------------------------------------

    @staticmethod
    def _prepare_context(
        ctx: AgentContext,
        step: dict[str, Any],
        content: str,
    ) -> None:
        """Prépare les métadonnées et le user_input."""
        ctx.metadata[META_ANALYSIS_STEP_KEY] = {
            "type": "analysis",
            "content": content,
        }

        ctx.metadata[META_ANALYSIS_INPUT_KEY] = content

        ctx.user_input = content


# ---------------------------------------------------------------------------
# PUBLIC API (fonction legacy pour compatibilité)
# ---------------------------------------------------------------------------

def build_analysis_context(
    ctx: AgentContext,
    step: dict[str, Any],
    content: str,
) -> AnalysisContext:
    """
    Crée un contexte d'analyse avec restauration.

    Args:
        ctx: Contexte original
        step: Step d'analyse
        content: Contenu à analyser

    Returns:
        AnalysisContext (avec méthode restore())
    """
    return AnalysisContext(ctx, step, content)
