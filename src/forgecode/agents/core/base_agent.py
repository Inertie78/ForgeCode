# agents/core/base_agent.py

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol

from forgecode.models.core.base import BaseLLM
from forgecode.core.logger import LoggerManager
from difflib import get_close_matches


@dataclass
class AgentContext:
    """
    Contexte unifié pour tous les agents.
    Compatible avec le pipeline autonome.
    """
    user_input: str
    history: List[Dict[str, str]]
    workspace_root: str
    metadata: Dict[str, Any]

    # Champs utilisés par CodingAgent, Reviewer, Debugger, Planner
    last_result: Any = None
    apply_fix: Any = None
    data: Dict[str, Any] = field(default_factory=dict)
    tool_name: Optional[str] = None
    tool_args: Optional[Dict[str, Any]] = None
    max_context_tokens: int = 4096
    test_result: Any = None

    # --- Patch storage pour isolation des exécutions ---
    _last_patch: Optional[Dict[str, Any]] = field(default=None, repr=False)

    # Référence à l'orchestrateur (pour accéder aux données persistantes)
    orchestrator: Any = None

    def set_last_patch(self, patch: Dict[str, Any]) -> None:
        """Stocke le dernier patch généré dans ce contexte."""
        self._last_patch = patch

    def get_last_patch(self) -> Optional[Dict[str, Any]]:
        """Récupère le dernier patch du contexte."""
        return self._last_patch

    def has_patch_for(self, path: str) -> bool:
        """Vérifie si un patch existe pour un chemin donné."""
        return self._last_patch is not None and self._last_patch.get("path") == path


class Tool(Protocol):
    name: str
    description: str

    async def run(self, **kwargs) -> Any: ...


class BaseAgent:
    """
    Agent de base modernisé :
    - fournit un wrapper LLM
    - fournit un accès aux toolsa
    """

    name: str = "BaseAgent"
    role: str = "base"

    def __init__(
        self,
        llm: BaseLLM,
        tools: Dict[str, Tool],
        memory: Any,
    ) -> None:
        self.llm = llm
        self.tools = tools
        self.memory = memory
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    # ------------------------------------------------------------------ #
    # API PRINCIPALE
    # ------------------------------------------------------------------ #

    async def run(self, ctx: AgentContext) -> Dict[str, Any]:
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # HELPERS LLM
    # ------------------------------------------------------------------ #

    async def llm_complete(self, system_prompt: str, messages: List[Dict[str, str]]) -> str:
        req = self.llm.build_request(
            system_prompt=system_prompt,
            messages=messages,
            tools=None,
            tool_choice=None,
        )
        res = await self.llm.complete(req)
        return res.text.strip()

    # ------------------------------------------------------------------ #
    # HELPERS TOOLS
    # ------------------------------------------------------------------ #

    def _suggest_tool(self, wrong: str) -> Optional[str]:
        matches = get_close_matches(wrong, self.tools.keys(), n=1, cutoff=0.6)
        return matches[0] if matches else None

    def get_tool(self, name: str) -> Tool:
        key = name.strip().lower()

        aliases = {
            "modifier le code": "ast_edit",
            "modifie le code": "ast_edit",
            "edit code": "ast_edit",
            "edit": "ast_edit",
            "write": "write_file",
            "read": "read_file",
            "lire fichier": "read_file",
            "écrire fichier": "write_file",
            "shell": "execute_shell",
            "terminal": "execute_shell",
        }

        key = aliases.get(key, key)

        tool = self.tools.get(key)
        if not tool:
            suggestion = self._suggest_tool(key)
            msg = f"Unknown tool: '{name}'."
            if suggestion:
                msg += f" Did you mean '{suggestion}'?"
            self.logger.error(f'🚨 {msg}')
            raise ValueError(msg)

        return tool

    # ------------------------------------------------------------------ #
    # MEMOIRE
    # ------------------------------------------------------------------ #

    async def remember(self, kind: str, data: Dict[str, Any]) -> None:
        if hasattr(self.memory, "add_event"):
            await self.memory.add_event(agent=self.name, kind=kind, data=data)
