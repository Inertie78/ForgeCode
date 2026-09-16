# agents/orchestrator/tool_registry/registry.py

"""Registre central des tools ForgeCode."""

from __future__ import annotations

import inspect
from typing import Any

from core.exceptions import ToolExecutionError
from core.logger import LoggerManager
from sandbox.manager import SandboxManager
from tools.base_tool import ToolResult

from .catalog import CATALOG
from .normalization import normalize_result
from .protocol import ToolProtocol

logger = LoggerManager.get_logger(__name__)


class ToolRegistry:
    """
    Registre central des tools ForgeCode.
    """

    def __init__(
        self,
        llm: Any = None,
        context: Any = None,
    ) -> None:
        self.llm = llm
        self.context = context

        self.tools: dict[str, ToolProtocol] = {}

        self._initialize_context()
        self._load_all()

    # ========================================================================
    # CONTEXT
    # ========================================================================

    def _initialize_context(self) -> None:
        """Initialise le contexte partagé par tous les tools."""
        if self.context is None:
            logger.warning(
                "⚠️ [ToolRegistry] No context provided. "
                "⚠️ Tools requiring sandbox/context may fail at runtime."
            )
            return

        self._inject_registry()
        self._initialize_sandbox()

    def _inject_registry(self) -> None:
        """Injecte le registry dans le contexte."""
        try:
            self.context.registry = self
        except (AttributeError, TypeError) as exc:
            logger.warning(
                "⚠️ [ToolRegistry] Cannot inject registry into context: %s",
                exc,
            )

    def _initialize_sandbox(self) -> None:
        """Initialise ou réutilise la sandbox du contexte."""
        workspace_root = getattr(self.context, "workspace_root", None)

        if workspace_root is None:
            logger.warning(
                "⚠️ [ToolRegistry] No workspace_root in context. "
                "⚠️ Sandbox was not initialized."
            )
            return

        existing_sandbox = getattr(self.context, "sandbox", None)

        if existing_sandbox is not None:
            logger.info("🔍 [ToolRegistry] Existing sandbox reused.")
            return

        try:
            self.context.sandbox = SandboxManager(workspace_root)
            logger.info(
                "🔍 [ToolRegistry] Sandbox initialized: %s",
                workspace_root,
            )
        except Exception as exc:
            logger.exception(
                "💥 [ToolRegistry] Failed to initialize sandbox: %s",
                exc,
            )
            raise ToolExecutionError(
                f"Failed to initialize sandbox: {exc}"
            ) from exc

    # ========================================================================
    # LOADING
    # ========================================================================

    def _load_all(self) -> None:
        logger.info("🔍 [ToolRegistry] Loading tools...")

        for category, factories in CATALOG.items():
            self._load_category(category, factories)

        logger.info(
            "🔍 [ToolRegistry] Loaded %d tools",
            len(self.tools),
        )

    def _load_category(
        self,
        category: str,
        factories: tuple,
    ) -> None:
        """Charge une catégorie de tools, tolérant aux erreurs."""
        loaded = 0

        for factory in factories:
            try:
                tool = factory(self.llm)
                self._register(tool)
                loaded += 1
            except Exception as exc:
                logger.error(
                    "🚨 [ToolRegistry] %s tool failed to load: %s",
                    category,
                    exc,
                )

        if loaded > 0:
            logger.info(
                "🔍 [ToolRegistry] %s tools loaded",
                category.capitalize(),
            )

    # ========================================================================
    # REGISTER
    # ========================================================================

    def _register(self, tool: Any) -> None:
        """Enregistre un tool."""
        if tool is None:
            raise TypeError("Cannot register None as a tool.")

        name = getattr(tool, "name", None)
        description = getattr(tool, "description", "")
        run_method = getattr(tool, "run", None)

        if not callable(run_method):
            raise TypeError("missing callable 'run' method")

        valid_name = self._validate_tool(tool, name, run_method)
        self._inject_tool_context(tool, valid_name)
        self._store_tool(valid_name, description, tool)

    @staticmethod
    def _validate_tool(
        tool: Any,
        name: Any,
        run_method: Any,
    ) -> str:
        """Valide le contrat runtime minimal d'un tool."""
        if not isinstance(name, str) or not name.strip():
            raise TypeError(
                "Invalid tool: missing valid 'name'. "
                f"Received: {type(tool).__name__}"
            )

        if not callable(run_method):
            raise TypeError(
                f"Invalid tool '{name}': "
                "missing callable 'run' method."
            )

        return name

    def _inject_tool_context(self, tool: Any, name: str) -> None:
        """Injecte le contexte partagé dans le tool."""
        try:
            tool.context = self.context
        except (AttributeError, TypeError) as exc:
            raise ToolExecutionError(
                f"Cannot inject context into tool '{name}': {exc}"
            ) from exc

    def _store_tool(
        self,
        name: str,
        description: str,
        tool: Any,
    ) -> None:
        """Stocke un tool dans le registry."""
        if name in self.tools:
            logger.warning(
                "⚠️ [ToolRegistry] Replacing existing tool: %s",
                name,
            )

        self.tools[name] = tool

        logger.info(
            "🔍 [ToolRegistry] Registered tool: %s - %s",
            name,
            description,
        )

    # ========================================================================
    # ACCESS
    # ========================================================================

    def __getitem__(self, name: str) -> Any:
        return self.get(name)

    def get(self, name: str) -> Any:
        """Retourne directement l'instance du tool."""
        try:
            return self.tools[name]
        except KeyError as exc:
            raise ToolExecutionError(
                f"Unknown tool: {name}"
            ) from exc

    def has(self, name: str) -> bool:
        return name in self.tools

    def list(self) -> list[str]:
        return sorted(self.tools.keys())

    # ========================================================================
    # EXECUTION
    # ========================================================================

    async def execute(
        self,
        name: str,
        **kwargs: Any,
    ) -> ToolResult:
        """Exécute un tool."""
        tool = self.get(name)

        logger.info(
            "🔍 [ToolRegistry] Executing tool '%s' with args=%s",
            name,
            kwargs,
        )

        try:
            raw_result = await self._call_tool(name, tool, kwargs)
            result = normalize_result(name, raw_result)

            logger.info(
                "🔍 [ToolRegistry] Tool '%s' completed: success=%s",
                name,
                result.success,
            )

            return result

        except ToolExecutionError:
            raise

        except Exception as exc:
            return self._execution_error(name, exc)

    async def _call_tool(
        self,
        name: str,
        tool: Any,
        kwargs: dict[str, Any],
    ) -> Any:
        """Appelle le tool et attend son résultat si nécessaire."""
        run_method = getattr(tool, "run", None)

        if not callable(run_method):
            raise ToolExecutionError(
                f"Tool '{name}' has no callable run method."
            )

        raw_result = run_method(**kwargs)

        if inspect.isawaitable(raw_result):
            return await raw_result

        return raw_result

    @staticmethod
    def _execution_error(
        name: str,
        exc: Exception,
    ) -> ToolResult:
        """Construit un résultat d'erreur d'exécution."""
        logger.exception(
            "💥 [ToolRegistry] Tool '%s' failed: %s",
            name,
            exc,
        )

        return ToolResult(
            success=False,
            output=None,
            error=str(exc),
            metadata={
                "tool": name,
                "exception_type": type(exc).__name__,
            },
        )


__all__ = ["ToolRegistry"]
