# agents/core/architect_agent.py

from __future__ import annotations

from typing import Any, Dict

from ..core.base_agent import BaseAgent, AgentContext
from forgecode.core.context.context_manager import ContextManager
from forgecode.utils.prompts.loader import PromptLoader
from forgecode.utils.json.extract import extract_json


class ArchitectAgent(BaseAgent):
    """
    Agent Architecte autonome :
    - analyse l'architecture actuelle
    - propose une structure / plan de refactor (JSON structuré)
    """

    name = "ArchitectAgent"
    role = "architect"

    def __init__(
        self,
        llm,
        tools,
        memory,
        context_manager: ContextManager,
    ):
        super().__init__(llm, tools, memory)
        self.context_manager = context_manager

        # --- MODIFICATION : Utiliser PromptLoader ---
        self.prompt_loader = PromptLoader("prompts/autonomous")
        self.system_prompt = self.prompt_loader.load("architect_agent.md")

    async def run(self, ctx: AgentContext) -> Dict[str, Any]:
        context_files = await self.context_manager.build_context(
            ctx.user_input
        )
        listing = "\n".join(
            f"- {cf['path']}" for cf in context_files[:50]
        )

        if self.llm is None:
            return {"goal": ctx.user_input, "steps": []}

        # Activation AST : informer l'architecte qu'il peut proposer
        # des refactors structurels.
        ast_guidance = (
            "If the requested change involves renaming symbols, "
            "renaming functions, deleting functions, inserting code "
            "at specific locations, replacing function bodies, or "
            "modifying return values, describe the structural intention "
            "clearly in natural language. "
            "Do NOT output any AST-specific step or tool name. "
            "The system will automatically convert structural intentions "
            "into AST operations."
        )

        user_prompt = (
            f"User request:\n{ctx.user_input}\n\n"
            f"Project file listing "
            f"(you MUST NOT invent files):\n{listing}\n\n"
            "IMPORTANT RULES:\n"
            "- You MUST answer ONLY with a strict JSON object.\n"
            "- No text before or after the JSON.\n"
            "- The JSON MUST contain at least: "
            '{"goal": ..., "steps": [...]}\n'
            f"\nAST REFACTOR RULES:\n{ast_guidance}\n"
        )

        req = self.llm.build_request(
            system_prompt=self.system_prompt,
            messages=[
                {"role": "user", "content": user_prompt}
            ],
            tools=None,
            tool_choice=None,
        )

        response = await self.llm.complete(req)
        text = response.text.strip()

        try:
            data = extract_json(text)
        except Exception:
            return {"goal": ctx.user_input, "steps": []}

        if not isinstance(data, dict):
            return {"goal": ctx.user_input, "steps": []}

        goal = data.get("goal", ctx.user_input)
        steps = data.get("steps", [])

        if not isinstance(steps, list):
            steps = []

        return {"goal": goal, "steps": steps}
