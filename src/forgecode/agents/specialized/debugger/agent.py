# agents/specialized/debugger/agent.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.utils.prompts.loader import PromptLoader

from forgecode.agents.core.base_agent import BaseAgent, AgentContext
from .detection import is_patch_related_operation
from .models import valid_no_fix_result
from .runner import run_debugger

logger = LoggerManager.get_logger(__name__)


class DebuggerAgent(BaseAgent):
    """
    Analyse les erreurs détectées par le ReviewerAgent
    et produit un résultat structuré exploitable par l'Executor.
    """

    name: str = "DebuggerAgent"
    role: str = "debugger"

    def __init__(
        self,
        llm,
        tools,
        memory,
    ) -> None:
        super().__init__(llm, tools, memory)

        self.prompt_loader = PromptLoader("prompts/autonomous")
        self.system_prompt = self.prompt_loader.load("debugger_agent.md")

    # ========================================================================
    # DÉTECTION PATCH
    # ========================================================================

    def _is_patch_related_operation(self, ctx: AgentContext) -> bool:
        """
        Détecte si l'opération en cours est liée à un patch.
        Ne PAS auto-approuver en cas de rejet de review ou d'erreur.
        """
        return is_patch_related_operation(ctx)

    # ========================================================================
    # RUN
    # ========================================================================

    async def run(
        self,
        ctx: AgentContext,
    ) -> dict[str, Any]:
        """
        Exécute le DebuggerAgent.
        """
        # Auto-approve si patch-related et aucun signal bloquant
        if self._is_patch_related_operation(ctx):
            logger.info(
                "🔍 [DEBUGGER] Patch-related operation detected "
                "- auto-approving"
            )
            return valid_no_fix_result()

        # Sinon, exécution normale
        return await run_debugger(
            llm=self.llm,
            system_prompt=self.system_prompt,
            ctx=ctx,
        )
