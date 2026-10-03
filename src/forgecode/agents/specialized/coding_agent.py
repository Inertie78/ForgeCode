# agents/specialized/coding_agent.py

from __future__ import annotations

from typing import Any

from forgecode.agents.core.base_agent import AgentContext, BaseAgent


class CodingAgent(BaseAgent):
    """
    CodingAgent autonome :

    - exécute uniquement les tools ;
    - n'appelle pas le LLM ;
    - renvoie le résultat brut normalisé.
    """

    name: str = "CodingAgent"
    role: str = "coding"

    def __init__(
        self,
        llm,
        tools,
        memory,
        context_manager=None,
    ) -> None:
        super().__init__(
            llm,
            tools,
            memory,
        )
        self.context_manager = context_manager

    def _get_tool_name(
        self,
        ctx: AgentContext,
    ) -> str | None:
        """Retourne le nom du tool demandé par le contexte."""

        return getattr(
            ctx,
            "tool_name",
            None,
        )

    def _get_tool_args(
        self,
        ctx: AgentContext,
    ) -> dict[str, Any]:
        """Retourne des arguments de tool normalisés."""

        tool_args = getattr(
            ctx,
            "tool_args",
            None,
        )

        if isinstance(tool_args, dict):
            return dict(tool_args)

        return {}

    def _get_workspace_root(
        self,
        ctx: AgentContext,
    ) -> str:
        """Détermine le répertoire de travail du tool."""

        cwd = getattr(
            ctx,
            "workspace_root",
            None,
        )

        if cwd is not None:
            return cwd

        if self.context_manager is not None:
            cwd = getattr(
                self.context_manager,
                "workspace_root",
                None,
            )

        return cwd or "."

    def _prepare_tool_args(
        self,
        ctx: AgentContext,
        tool_name: str,
    ) -> dict[str, Any]:
        """Prépare les arguments avant l'exécution du tool."""

        tool_args = self._get_tool_args(ctx)
        cwd = self._get_workspace_root(ctx)

        tool_args.setdefault(
            "cwd",
            cwd,
        )

        if tool_name == "ast_edit":
            tool_args.pop("cwd", None)

        return tool_args

    @staticmethod
    def _normalize_result(result: Any) -> dict[str, Any]:
        """Normalise le résultat d'un tool."""

        if result is None:
            return {"result": None}

        if isinstance(
            result,
            (str, dict, list, int, float, bool),
        ):
            return {"result": result}

        return {"result": str(result)}

    @staticmethod
    def _tool_not_found(
        tool_name: str,
    ) -> dict[str, Any]:
        """Construit la réponse pour un tool inconnu."""

        return {
            "error": f"Unknown tool: {tool_name}",
            "fixable": False,
        }

    @staticmethod
    def _execution_error(
        exc: Exception,
    ) -> dict[str, Any]:
        """Construit la réponse pour une erreur d'exécution."""

        return {
            "error": str(exc),
            "fixable": True,
        }

    async def _execute_tool(
        self,
        tool,
        tool_args: dict[str, Any],
    ) -> dict[str, Any]:
        """Exécute et normalise un tool."""

        try:
            result = await tool.run(**tool_args)
            return self._normalize_result(result)

        except Exception as exc:
            return self._execution_error(exc)

    async def run(
        self,
        ctx: AgentContext,
    ) -> Any:
        """Exécute le tool demandé par le contexte."""

        tool_name = self._get_tool_name(ctx)

        if tool_name is None:
            return {"result": "done"}

        if tool_name not in self.tools:
            return self._tool_not_found(tool_name)

        tool = self.tools[tool_name]
        tool_args = self._prepare_tool_args(
            ctx,
            tool_name,
        )

        return await self._execute_tool(
            tool,
            tool_args,
        )
