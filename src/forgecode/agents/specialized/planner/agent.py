# agents/specialized/planner/agent.py

"""
PlannerAgent - Agent responsable de la génération de plans.

Responsabilité unique : orchestrer les modules du planner
pour générer, extraire et valider un plan.

Découpage :
    - _build_context     : construit le contexte
    - _generate_raw_plan : interroge le LLM
    - _empty_plan        : plan vide de fallback
    - run                : point d'entrée public
"""

from __future__ import annotations

import asyncio
import re

from typing import Any

from forgecode.core.config import RUNTIME_SETTINGS, get_settings
from forgecode.core.context.context_manager import ContextManager
from forgecode.utils.prompts.loader import PromptLoader

from forgecode.agents.core.base_agent import AgentContext, BaseAgent

from .context import build_context, build_context_snippet
from .extraction import extract_plan
from .plan_validator import validate_plan
from .prompts import build_request, build_user_prompt

# Timeout de l'appel LLM du planner (secondes).
# Lu depuis settings.json → ollama.planner_timeout_s.
# Doit rester < test_command_timeout_s du test runner.
FALLBACK_PLANNER_TIMEOUT_S = 420.0

def _load_planner_timeout() -> float:
    ollama_cfg = RUNTIME_SETTINGS.get("ollama", {})
    if not isinstance(ollama_cfg, dict):
        return FALLBACK_PLANNER_TIMEOUT_S

    return float(
        ollama_cfg.get(
            "planner_timeout_s",
            FALLBACK_PLANNER_TIMEOUT_S,
        )
    )


PLANNER_LLM_TIMEOUT = _load_planner_timeout()

# ---------------------------------------------------------------------------
# AGENT
# ---------------------------------------------------------------------------

class PlannerAgent(BaseAgent):
    """
    Agent responsable de la génération et de la validation
    des plans.
    """

    name: str = "PlannerAgent"
    role: str = "planner"

    def __init__(
        self,
        llm: Any,
        tools: Any,
        memory: Any,
        context_manager: ContextManager,
    ) -> None:
        super().__init__(llm, tools, memory)

        self.context_manager = context_manager
        self.settings = get_settings()
        self.prompt_loader = PromptLoader()
        self.system_prompt = self.prompt_loader.load("planner_agent.md")

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(
        self,
        ctx: AgentContext,
    ) -> dict[str, Any]:
        """
        Génère, extrait et valide un plan.

        Args:
            ctx: AgentContext

        Returns:
            Plan validé
        """
        logger = self.logger

        logger.info("🔍 [PLANNER] Starting plan generation")

        # 0. Deterministic fallback (append-only, no LLM needed)
        deterministic = self._try_deterministic_plan(ctx.user_input)
        if deterministic is not None:
            logger.info(
                "🔍 [PLANNER] Deterministic plan (no LLM): %d steps",
                len(deterministic),
            )
            return {"goal": ctx.user_input, "steps": deterministic}

        # 1. Construire le contexte
        context_files, allowed_paths = await self._build_context(ctx)

        # 2. Vérifier le LLM
        if self.llm is None:
            logger.warning(
                "⚠️ [PLANNER] No LLM available, "
                "returning empty plan"
            )
            return self._empty_plan(ctx.user_input)

        # 3. Construire le snippet
        context_snippet = build_context_snippet(context_files)

        # 4. Générer le plan brut
        plan = await self._generate_raw_plan(
            ctx,
            allowed_paths,
            context_snippet,
        )

        # 5. Valider le plan
        plan = validate_plan(plan, allowed_paths, logger)

        logger.info(
            "🔍 [PLANNER] Final plan generated with %d steps",
            len(plan["steps"]),
        )

        return plan

    # ------------------------------------------------------------------
    # HELPERS - DETERMINISTIC FALLBACK
    # ------------------------------------------------------------------

    @staticmethod
    def _try_deterministic_plan(query: str) -> list[dict[str, Any]] | None:
        """Generate a plan without LLM for well-known patterns.

        Some instructions are trivial enough that a deterministic
        plan is more reliable than asking the LLM. Currently handles:
        - "Append X to Y" / "Ajouter X à Y" -> append_file

        The sandbox root IS `workspace/`, so paths must be relative
        to it (no `workspace/` prefix). If the query contains
        `workspace/`, we strip it.

        Returns None if no pattern matches (fall through to LLM).
        """
        match = re.search(
            r'(?:append|ajouter|rajoute)\s+["\']([^"\']+)["\']\s+'
            r'(?:to|à|a|dans)\s+([\w./\-]+)',
            query.strip(),
            flags=re.IGNORECASE,
        )
        if not match:
            return None

        content = match.group(1)
        path = match.group(2).strip()

        # Strip workspace/ prefix if present (sandbox-relative paths only)
        if path.startswith("workspace/"):
            path = path[len("workspace/"):]

        return [
            {
                "type": "edit",
                "tool": "append_file",
                "path": path,
                "content": content + "\n",
            },
            {"type": "finish"},  # ← AJOUTE CE STEP
        ]
    
    # ------------------------------------------------------------------
    # HELPERS - CONTEXT
    # ------------------------------------------------------------------

    async def _build_context(
        self,
        ctx: AgentContext,
    ) -> tuple[list[dict[str, Any]], list[str]]:
        """Construit le contexte et la liste des chemins autorisés."""
        return await build_context(
            self.context_manager,
            ctx.user_input,
        )

    # ------------------------------------------------------------------
    # HELPERS - RAW PLAN
    # ------------------------------------------------------------------

    async def _generate_raw_plan(
        self,
        ctx: AgentContext,
        allowed_paths: list[str],
        context_snippet: str,
    ) -> dict[str, Any]:
        """
        Interroge le LLM et extrait le plan brut.

        Version 100% générique - laisse le LLM décider.
        """
        self.logger.debug("🔧 _generate_raw_plan CALLED")
        self.logger.debug(
            "🔧 ctx.user_input: %s",
            ctx.user_input[:100],
        )

        user_prompt = build_user_prompt(
            ctx.user_input,
            context_snippet,
            ctx,
            self.logger,
        )

        request = build_request(
            self.system_prompt,
            user_prompt,
            self.llm.config,
        )

        try:
            response = await asyncio.wait_for(
                self.llm.complete(request),
                timeout=PLANNER_LLM_TIMEOUT,
            )
            text = (
                response.text.strip()
                if hasattr(response, "text")
                else ""
            )

            self.logger.debug(
                "🔧 [PLANNER RAW] %r",
                text[:500] if text else "",
            )

            if not text:
                self.logger.error(
                    "🚨 [PLANNER] Empty response from LLM"
                )
                return self._empty_plan(ctx.user_input)

            return extract_plan(
                text,
                ctx.user_input,
                self.logger,
            )

        except asyncio.TimeoutError:
            self.logger.error(
                "🚨 [PLANNER] LLM call timeout after %.0fs",
                PLANNER_LLM_TIMEOUT,
            )
            return self._empty_plan(ctx.user_input)

        except Exception as e:
            self.logger.error(
                "🚨 [PLANNER] Error calling LLM: %s",
                e,
            )
            return self._empty_plan(ctx.user_input)

    # ------------------------------------------------------------------
    # HELPERS - EMPTY PLAN
    # ------------------------------------------------------------------

    @staticmethod
    def _empty_plan(goal: str) -> dict[str, Any]:
        """Construit un plan vide de fallback."""
        return {
            "goal": goal,
            "steps": [],
        }
