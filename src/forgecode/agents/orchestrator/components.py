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
        """
        Résout le LLM par défaut pour les outils (ToolRegistry).

        IMPORTANT : ne charge PAS le modèle eagerly. On retourne un
        LazyLLM qui chargera à la première utilisation. Sans ça, le
        LlamaCppLLM est chargé au build_orchestrator, puis évincé par
        le planner → l'outil garde une référence dangling → segfault.
        """
        # Cas 1 : LLM injecté explicitement (tests, usage direct)
        if self.config.llm is not None:
            return self.config.llm

        # Cas 2 : pas de manager → rien à faire
        if self.config.model_manager is None:
            return None

        # Cas 3 : manager → LazyLLM pour le rôle des outils
        # On utilise le rôle 'coding' car c'est celui qui produit du
        # code (l'outil generate_patch appelle un LLM codeur).
        try:
            return self._get_lazy_llm("coding")
        except Exception as exc:  # noqa: BLE001
            self._logger.warning(
                "⚠️ [ToolRegistry] Failed to build LazyLLM: %s", exc
            )
            return None

    def _get_lazy_llm(self, role: str) -> Any:
        """
        Retourne un LazyLLM pour le rôle donné.

        Note : _init_tools est appelé AVANT _build_agent_factory,
        donc self.agent_factory n'existe pas encore à ce moment.
        On utilise getattr() pour éviter l'AttributeError, et on
        crée un proxy ad hoc. Le manager reste partagé, donc le
        mono-instance fonctionne quand même (même modèle chargé).

        Si la factory existe déjà (cas nominal hors init), on
        utilise son cache pour partager le proxy.
        """
        # Essai 1 : factory déjà construite (partage du cache)
        factory = getattr(self, "agent_factory", None)
        if factory is not None and hasattr(factory, "_llm_for"):
            return factory._llm_for(role)

        # Essai 2 : création ad hoc (cas init avant factory)
        from forgecode.models.core.lazy_llm import LazyLLM

        config = self.config.model_manager.get_config_for_role(role)
        self._logger.info(
            "🔍 [ToolRegistry] Using ad-hoc LazyLLM proxy "
            "for role '%s'",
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
        # `self.tools` est un ToolRegistry (créé par _init_tools).
        # On extrait son dict interne pour `tools`, et on passe le
        # ToolRegistry lui-même pour le quality gate (.execute()).
        tools_dict = (
            self.tools.tools
            if hasattr(self.tools, "tools")
            else self.tools
        )
        return PatchPipeline(
            tools=tools_dict,
            reviewer_strict=None,  # défini après create_reviewer_strict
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
