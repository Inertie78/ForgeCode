# agents/react/step_executor.py

import json


class ReactStepExecutor:
    """
    Exécute un step ReAct aligné ForgeCode :
    - finish
    - tool
    - logging structuré
    - erreurs ReAct propres
    - mémoire
    """

    # ------------------------------------------------------------------
    # Constructeur mis à jour
    # ------------------------------------------------------------------
    # ReActLoop passe désormais un ToolRegistry global au StepExecutor.
    # Ce constructeur optionnel permet d'injecter ce registry sans casser
    # la compatibilité avec les anciens appels.
    def __init__(self, tool_registry=None):
        self.tool_registry = tool_registry

    # ------------------------------------------------------------------
    # Helpers internes
    # ------------------------------------------------------------------

    def _validate_react_format(self, action, action_input, step_num):
        """Valide le format ReAct (action + JSON)."""
        if not isinstance(action, str) or not action.strip():
            raise ValueError(f"[ReAct] Invalid or missing Action at step {step_num}")

        if not isinstance(action_input, dict):
            raise ValueError(f"[ReAct] ActionInput must be a JSON object at step {step_num}")

        try:
            json.dumps(action_input)
        except Exception as exc:
            raise ValueError(
                f"[ReAct] ActionInput is not valid JSON at step {step_num}"
            ) from exc

        return action.strip()

    async def _handle_finish(self, agent, ctx, step_num, thought, action_input, tpl):
        """Traite l'action finish."""
        final = action_input.get("output") or thought

        agent.logger.info(
            tpl(
                "REACT_FINISH_LOG",
                AGENT=agent.name,
                STEP=step_num,
                FINAL=final,
            )
        )

        await agent.remember(
            "final_answer",
            {
                "step": step_num,
                "ctx": ctx.user_input if ctx else None,
                "answer": final,
            },
        )

        return final, True

    def _resolve_tool(self, agent, action, step_num):
        """Récupère l’outil ou propose une suggestion."""
        try:
            return agent.get_tool(action)
        except ValueError as e:
            suggestion = getattr(agent, "_suggest_tool", lambda x: None)(action)
            msg = f"[ReAct] Unknown tool '{action}' at step {step_num}."
            if suggestion:
                msg += f" Did you mean '{suggestion}'?"
            agent.logger.error(f'🚨 {msg}')
            raise ValueError(msg) from e

    async def _execute_tool(self, tool, action, action_input, agent, step_num, tpl):
        """Exécute un outil avec gestion d’erreur + logging + mémoire."""
        try:
            result = await tool.run(**action_input)
        except Exception as e:
            agent.logger.error(
                tpl(
                    "🚨 REACT_ERROR_LOG",
                    AGENT=agent.name,
                    STEP=step_num,
                    ERROR=str(e),
                )
            )
            raise

        agent.logger.info(
            tpl(
                "🔍 REACT_TOOL_LOG",
                AGENT=agent.name,
                STEP=step_num,
                ACTION=action,
                RESULT=str(result)[:200],
            )
        )

        await agent.remember(
            "tool_result",
            {
                "step": step_num,
                "tool": action,
                "input": action_input,
                "result": result,
            },
        )

        return result, False

    # ------------------------------------------------------------------
    # Méthode principale
    # ------------------------------------------------------------------

    async def execute(self, agent, ctx, step_num, thought, action, action_input, tpl):
        """Exécute un step ReAct (finish ou outil)."""

        # 1) Validation
        try:
            action = self._validate_react_format(action, action_input, step_num)
        except Exception as e:
            agent.logger.error(
                tpl(
                    "🚨 REACT_ERROR_LOG",
                    AGENT=agent.name,
                    STEP=step_num,
                    ERROR=str(e),
                )
            )
            raise

        # 2) Finish
        if action.lower() in ("finish", "final", "done"):
            return await self._handle_finish(agent, ctx, step_num, thought, action_input, tpl)

        # 3) Outil
        tool = self._resolve_tool(agent, action, step_num)
        return await self._execute_tool(tool, action, action_input, agent, step_num, tpl)
