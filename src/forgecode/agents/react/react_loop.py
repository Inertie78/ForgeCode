# agents/react/react_loop.py

from __future__ import annotations

import json
from typing import Any, Callable, Dict

from forgecode.core.config import get_settings
from forgecode.agents.orchestrator.tool_registry import ToolRegistry

from .parser import ReactParser
from .step_executor import ReactStepExecutor
from .templates import ReactTemplateEngine

class ReActLoop:
    """
    Boucle ReAct alignée avec l'architecture ForgeCode.

    ```
    - Thought / Action / ActionInput
    - Une seule action par step
    - System prompt ReAct + system prompt agent
    - Nettoyage automatique
    - Sécurité renforcée
    """

    def __init__(self, max_steps: int = 8, llm=None) -> None:
        self.max_steps = max_steps
        self.parser = ReactParser()
        self.settings = get_settings()

        # Typage explicite pour permettre à Pylint de comprendre
        # l'opération de membership dans _validate_action().
        self.allowed_tools: set[str] = set()

        # Template engine ReAct
        self.tpl_engine = ReactTemplateEngine()

        # ToolRegistry global
        self.tool_registry = ToolRegistry(llm=llm)

        # StepExecutor reçoit le registry
        self.executor = ReactStepExecutor(
            tool_registry=self.tool_registry
        )

    # ------------------------------------------------------------------
    # Helpers internes
    # ------------------------------------------------------------------

    def _clean_raw(self, raw: str) -> str:
        """Supprime les actions multiples générées par le LLM."""
        if not raw or not isinstance(raw, str):
            return ""

        parts = raw.split("Action:")
        return parts[0] + "Action:" + parts[1] if len(parts) > 2 else raw

    def _validate_action(self, action: str, step: int, agent) -> str:
        """Valide l'action et propose une suggestion si nécessaire."""
        if not action or not action.strip():
            raise ValueError(
                f"[ReAct] Missing or invalid Action at step {step}"
            )

        action = action.strip()

        # Autoriser finish / final / done
        if action.lower() in ("finish", "final", "done"):
            return action

        # Vérification des outils autorisés
        if self.allowed_tools and action not in self.allowed_tools:
            suggestion = getattr(
                agent,
                "_suggest_tool",
                lambda x: None,
            )(action)

            msg = f"[ReAct] Invalid tool '{action}' at step {step}."

            if suggestion:
                msg += f" Did you mean '{suggestion}'?"

            raise ValueError(msg)

        return action

    def _append_transcript(
        self,
        transcript: str,
        thought: str,
        action: str,
        action_input: Dict[str, Any],
    ) -> str:
        """Construit le transcript proprement."""
        try:
            action_input_str = json.dumps(action_input)
        except TypeError:
            action_input_str = str(action_input)

        return (
            transcript
            + f"\nThought: {thought}\n"
            + f"Action: {action}\n"
            + f"ActionInput: {action_input_str}\n"
        )

    # ------------------------------------------------------------------
    # Boucle principale
    # ------------------------------------------------------------------

    async def run(
        self,
        agent,
        ctx,
        system_prompt_key: str,
        build_prompt: Callable[[str, Dict[str, Any], Any], str],
    ) -> str:
        """Exécute la boucle ReAct."""
        del system_prompt_key

        transcript = ""
        state: Dict[str, Any] = {}

        # System prompt ReAct
        react_system_prompt = self.tpl_engine.tpl(
            "REACT_SYSTEM_PROMPT"
        )

        # Chaque agent possède son propre system prompt
        agent_system_prompt = getattr(
            agent,
            "system_prompt",
            "",
        )

        # Fusion des deux system prompts
        system_prompt = (
            react_system_prompt
            + "\n\n"
            + agent_system_prompt
        )

        # Informer l'agent des tools disponibles
        self.allowed_tools = set(self.tool_registry.tools.keys())
        agent.allowed_tools = list(self.allowed_tools)

        for step in range(1, self.max_steps + 1):
            agent.logger.info(
                self.tpl_engine.tpl(
                    "REACT_STEP_START",
                    AGENT=agent.name,
                    STEP=step,
                )
            )

            # 1) Génération du prompt utilisateur
            prompt = build_prompt(
                transcript,
                state,
                ctx,
            )

            messages = [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ]

            # 2) Appel LLM + nettoyage
            raw = self._clean_raw(
                await agent.llm_complete(
                    system_prompt,
                    messages,
                )
            )

            if not raw:
                raise ValueError(
                    f"[ReAct] Empty LLM output at step {step}"
                )

            if self.settings.debug:
                agent.logger.debug(
                    "🔧 [DEBUG] RAW LLM OUTPUT (step=%s): %r",
                    step,
                    raw,
                )

            # 3) Parsing
            thought, action, action_input = self.parser.parse(raw)

            if self.settings.debug:
                agent.logger.debug(
                    "🔧 [DEBUG] PARSED thought=%s, action=%s, "
                    "🔧 action_input=%s",
                    thought,
                    action,
                    action_input,
                )

            # 4) Validation
            action = self._validate_action(
                action,
                step,
                agent,
            )

            # 5) Mémoire
            await agent.remember(
                "thought",
                {
                    "step": step,
                    "thought": thought,
                },
            )

            await agent.remember(
                "action",
                {
                    "step": step,
                    "action": action,
                },
            )

            await agent.remember(
                "action_input",
                {
                    "step": step,
                    "input": action_input,
                },
            )

            agent.logger.info(
                self.tpl_engine.tpl(
                    "REACT_THOUGHT_LOG",
                    AGENT=agent.name,
                    STEP=step,
                    THOUGHT=thought,
                    ACTION=action,
                )
            )

            # 6) Transcript
            transcript = self._append_transcript(
                transcript,
                thought,
                action,
                action_input,
            )

            # 7) Exécution réelle du tool
            result, finished = await self.executor.execute(
                agent=agent,
                ctx=ctx,
                step_num=step,
                thought=thought,
                action=action,
                action_input=action_input,
                tpl=self.tpl_engine.tpl,
            )

            if finished:
                agent.logger.info(
                    self.tpl_engine.tpl(
                        "REACT_STEP_END",
                        AGENT=agent.name,
                        STEP=step,
                    )
                )
                return result

            # 8) Observation
            await agent.remember(
                "observation",
                {
                    "step": step,
                    "result": result,
                },
            )

            transcript += (
                f"\nObservation: {result}\n"
                "Reflection:\n"
            )

            state["last_result"] = result

        # 9) Trop d'étapes
        msg = self.tpl_engine.tpl("REACT_MAX_STEPS")
        agent.logger.warning(f'⚠️ {msg}')

        return msg
