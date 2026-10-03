# agents/orchestrator/tool_registry/registry.py

"""Registre central des tools ForgeCode."""
from __future__ import annotations

from typing import Any

from forgecode.core.exceptions import ToolExecutionError
from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import ToolResult

from . import context_setup, execution, loader
from .protocol import ToolProtocol

logger = LoggerManager.get_logger(__name__)


class ToolRegistry:
    """Registre central des tools ForgeCode."""

    def __init__(self, llm: Any = None, context: Any = None) -> None:
        self.llm = llm
        self.context = context
        self.tools: dict[str, ToolProtocol] = {}

        context_setup.initialize_context(self, context)
        loader.load_all(self)

    def __getitem__(self, name: str) -> Any:
        return self.get(name)

    def get(self, name: str) -> Any:
        try:
            return self.tools[name]
        except KeyError as exc:
            raise ToolExecutionError(f"Unknown tool: {name}") from exc

    def has(self, name: str) -> bool:
        return name in self.tools

    def list(self) -> list[str]:
        return sorted(self.tools.keys())

    async def execute(self, name: str, **kwargs: Any) -> ToolResult:
        return await execution.execute_tool(self, name, **kwargs)


__all__ = ["ToolRegistry"]
