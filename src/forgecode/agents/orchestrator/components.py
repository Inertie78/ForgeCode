# agents/orchestrator/components.py

from __future__ import annotations

from typing import Any

from forgecode.core.context.context_manager import ContextManager
from forgecode.core.logger import LoggerManager
from forgecode.memory.manager import MemoryManager

from forgecode.agents.orchestrator.agent_factory import AgentFactory
from forgecode.agents.orchestrator.backup_manager import FileBackupManager
from forgecode.agents.orchestrator.context_factory import ContextFactory
from forgecode.agents.orchestrator.patch_pipeline import PatchPipeline
from forgecode.agents.orchestrator.tool_registry import ToolRegistry

from .config import OrchestratorConfig


class OrchestratorComponents:
    """
    Regroupe tous les composants lourds de l'orchestrateur :
        - tools registry
        - patch pipeline
        - backup manager
        - agent factory
        - agents créés
        - context factory
    """

    def __init__(
        self,
        config: OrchestratorConfig,
        runtime_settings: dict[str, Any],
    ) -> None:
        self._logger = LoggerManager.get_logger(self.__class__.__name__)
        self.config = config
        self.runtime_settings = runtime_settings

        # Core
        self.memory = self._build_memory()
        self.context_manager = self._build_context_manager()
        self.tools = self._init_tools()
        self.backup_manager = FileBackupManager()
        self.patch_pipeline = self._build_patch_pipeline()
        self.agent_factory = self._build_agent_factory()
        self.agents = self._build_agents()
        self.context_factory = self._build_context_factory()

    # ------------------------------------------------------------------
    # CORE
    # ------------------------------------------------------------------

    def _build_memory(self) -> Any:
        if self.config.memory is not None:
            return self.config.memory
        return MemoryManager().get_memory()

    def _build_context_manager(self) -> Any:
        if self.config.context_manager is not None:
            return self.config.context_manager
        return ContextManager(self.config.workspace_root)

    # ------------------------------------------------------------------
    # TOOLS
    # ------------------------------------------------------------------

    def _init_tools(self) -> Any:
        if self.config.tools is not None:
            return self.config.tools

        self._logger.info(
            "🔍 [ToolRegistry] Loading all tools for orchestrator"
        )

        default_llm = self._resolve_default_llm()

        return ToolRegistry(
            llm=default_llm,
            context=self.context_manager,
        )

    def _resolve_default_llm(self) -> Any:
        if self.config.llm is not None:
            return self.config.llm

        if self.config.model_manager is None:
            return None

        try:
            name = self.config.model_manager.get_current()
            if not name:
                self._logger.warning(
                    "⚠️ [ToolRegistry] get_current() returned None"
                )
                return None

            self._logger.info(
                "🔍 [ToolRegistry] Using default LLM from "
                "model_manager: %s",
                name,
            )
            return self.config.model_manager.get(name)

        except Exception as exc:
            self._logger.warning(
                "⚠️ [ToolRegistry] Failed to get LLM: %s", exc
            )
            return None

    # ------------------------------------------------------------------
    # PATCH PIPELINE
    # ------------------------------------------------------------------

    def _build_patch_pipeline(self) -> Any:
        return PatchPipeline(
            tools=self.tools,
            reviewer_strict=None,  # défini après create_reviewer_strict
            min_score=self.config.min_score,
            backup_manager=self.backup_manager,
        )

    # ------------------------------------------------------------------
    # AGENT FACTORY
    # ------------------------------------------------------------------

    def _build_agent_factory(self) -> Any:
        factory = AgentFactory(
            llm=self.config.llm,
            tools=self.tools,
            memory=self.memory,
            context_manager=self.context_manager,
            min_score=self.config.min_score,
            model_manager=self.config.model_manager,
        )

        performance = self.runtime_settings.get("performance", {})
        factory.default_temperature = float(
            performance.get("default_temperature", 0.2)
        )

        return factory

    # ------------------------------------------------------------------
    # AGENTS
    # ------------------------------------------------------------------

    def _build_agents(self) -> dict[str, Any]:
        factory = self.agent_factory

        planner = self.config.planner or factory.create_planner()
        analysis = self.config.analysis or factory.create_analysis()
        coding = self.config.coding or factory.create_coding()
        debugger = self.config.debugger or factory.create_debugger()
        reviewer = self.config.reviewer or factory.create_reviewer()
        reviewer_strict = factory.create_reviewer_strict()
        architect = self.config.architect or factory.create_architect()

        # Injection tardive dans le patch pipeline
        self.patch_pipeline.reviewer_strict = reviewer_strict

        return {
            "planner": planner,
            "analysis": analysis,
            "coding": coding,
            "debugger": debugger,
            "reviewer": reviewer,
            "reviewer_strict": reviewer_strict,
            "architect": architect,
        }

    # ------------------------------------------------------------------
    # CONTEXT FACTORY
    # ------------------------------------------------------------------

    def _build_context_factory(self) -> Any:
        factory = ContextFactory(
            self.context_manager.workspace_root
        )
        return factory
