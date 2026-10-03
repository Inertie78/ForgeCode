# agents/specialized/reviewer/agent.py

from __future__ import annotations

from typing import Any, Dict

from forgecode.agents.core.base_agent import BaseAgent, AgentContext
from forgecode.utils.prompts.loader import PromptLoader

from .auto_approve import should_auto_approve
from .content_fetcher import get_review_content
from .runner import run_reviewer
from .step_info import get_step_info


class ReviewerAgent(BaseAgent):
    """
    Agent responsable de la revue des modifications.

    Architecture :
        - Auto-approbation pour les actions sans impact sur le code
        - Récupération du contenu depuis la source de vérité (workspace)
        - Évaluation par le LLM
        - Retour structuré

    Principe de conception :
        La source de vérité est le workspace, pas le résultat du tool.
    """

    name: str = "ReviewerAgent"
    role: str = "reviewer"

    def __init__(self, llm, tools, memory) -> None:
        super().__init__(llm, tools, memory)
        self.prompt_loader = PromptLoader("prompts/autonomous")
        self.system_prompt = self.prompt_loader.load("reviewer_agent.md")

    # ---------------------------------------------------------
    # Méthodes publiques (compat avec l'ancienne API)
    # ---------------------------------------------------------

    def _get_step_info(self, ctx: AgentContext) -> tuple[str, str]:
        """Récupère le type de step et le tool depuis le contexte."""
        return get_step_info(ctx)

    def _should_auto_approve(self, ctx: AgentContext) -> bool:
        """Détermine si une étape doit être automatiquement approuvée."""
        return should_auto_approve(ctx)

    def _get_review_content(self, ctx: AgentContext) -> str | None:
        """Récupère le contenu à reviewer depuis la source de vérité."""
        return get_review_content(ctx)

    # ---------------------------------------------------------
    # Run
    # ---------------------------------------------------------

    async def run(self, ctx: AgentContext) -> Dict[str, Any]:
        """
        Exécute le ReviewerAgent.

        Délègue toute la logique à `run_reviewer`.
        """
        return await run_reviewer(
            llm=self.llm,
            system_prompt=self.system_prompt,
            ctx=ctx,
        )
