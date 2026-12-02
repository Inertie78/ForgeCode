# agents/orchestrator/components.py

from __future__ import annotations

from typing import Any

from forgecode.core.context.context_manager import ContextManager
from forgecode.core.logger import LoggerManager
from forgecode.memory.manager import MemoryManager


from forgecode.agents.orchestrator.agent_factory import AgentFactory
from forgecode.agents.orchestrator.backup_manager import FileBackupManager
from forgecode.agents.orchestrator.context_factory import ContextFactory
from forgecode.agents.orchestrator.events.bus import AgentEventBus
from forgecode.agents.orchestrator.patch_pipeline import PatchPipeline
from forgecode.agents.orchestrator.tool_registry import ToolRegistry

from .config import OrchestratorConfig

class OrchestratorComponents:
    """
    Regroupe tous les composants lourds de l'orchestrateur :
        - event bus (observabilité)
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

        # Event bus — créé EN PREMIER car les composants publient dessus
        self.event_bus = AgentEventBus()

        # Core
        self.memory = self._build_memory()
        self.procedural_memory = self._build_procedural_memory()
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

    def _build_procedural_memory(self) -> Any:
        """Construit la mémoire procédurale (bloc 33b) — D34.2-03.

        Ordre de priorité :
        1. ``config.procedural_memory`` (injection explicite — tests, custom).
        2. ``config.enable_procedural_memory`` → factory par défaut.
        3. Sinon ``None`` (rétrocompat 34.1 : pas de recall en prod par défaut).

        Ne lève jamais : une indisponibilité (deps manquantes, init
        SBERT/Chroma qui échoue) est dégradée en warning + ``None``.
        Le chargement SBERT est coûteux (~400 MB) — d'où l'opt-in.
        """
        if self.config.procedural_memory is not None:
            return self.config.procedural_memory
        if not self.config.enable_procedural_memory:
            return None
        try:
            from forgecode.memory.procedural import (
                build_default_procedural_memory,
            )

            return build_default_procedural_memory()
        except Exception as exc:  # noqa: BLE001
            self._logger.warning(
                "procedural memory unavailable, recall disabled: %s",
                exc,
            )
            return None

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
        """Résout le LLM par défaut pour les outils (LazyLLM)."""
        if self.config.llm is not None:
            return self.config.llm
        if self.config.model_manager is None:
            return None
        try:
            return self._get_lazy_llm("coding")
        except Exception as exc:  # noqa: BLE001
            self._logger.warning(
                "⚠️ [ToolRegistry] Failed to build LazyLLM: %s", exc
            )
            return None

    def _get_lazy_llm(self, role: str) -> Any:
        """Retourne un LazyLLM pour le rôle donné."""
        factory = getattr(self, "agent_factory", None)
        if factory is not None and hasattr(factory, "_llm_for"):
            return factory._llm_for(role)

        from forgecode.models.core.lazy_llm import LazyLLM

        config = self.config.model_manager.get_config_for_role(role)
        self._logger.info(
            "🔍 [ToolRegistry] Using ad-hoc LazyLLM proxy for role '%s'",
            role,
        )
        return LazyLLM(
            role=role,
            manager=self.config.model_manager,
            config=config,
        )

    # ------------------------------------------------------------------
    # PATCH PIPELINE
    # ------------------------------------------------------------------

    def _build_patch_pipeline(self) -> Any:
        tools_dict = (
            self.tools.tools
            if hasattr(self.tools, "tools")
            else self.tools
        )
        return PatchPipeline(
            tools=tools_dict,
            reviewer_strict=None,  # injecté tardivement
            min_score=self.config.min_score,
            backup_manager=self.backup_manager,
            tool_registry=self.tools,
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
        return ContextFactory(self.context_manager.workspace_root)
