# agents/orchestrator/agent_factory.py

from __future__ import annotations

from typing import Any, Dict, Optional, Union

from forgecode.agents.specialized.analysis_agent import AnalysisAgent
from forgecode.agents.specialized.coding_agent import CodingAgent
from forgecode.agents.specialized.planner import PlannerAgent
from forgecode.agents.specialized.debugger import DebuggerAgent
from forgecode.agents.specialized.reviewer import ReviewerAgent
from forgecode.agents.specialized.reviewer_strict import ReviewerStrictAgent
from forgecode.agents.core.architect_agent import ArchitectAgent

from forgecode.core.model_router import ModelRouter
from forgecode.core.logger import LoggerManager
from forgecode.agents.orchestrator.tool_registry import ToolRegistry

from forgecode.models.core.lazy_llm import LazyLLM

logger = LoggerManager.get_logger(__name__)


ToolSource = Optional[
    Union[
        Dict[str, Any],
        ToolRegistry,
    ]
]


class AgentFactory:
    """
    Crée les agents spécialisés avec le bon modèle selon leur rôle.

    IMPORTANT :

        Chaque rôle possède son agent dédié.

        planner
            -> génère les plans

        analysis
            -> analyse uniquement

        architect
            -> architecture uniquement

        coding
            -> modification de code

        debugger
            -> correction après erreur

        reviewer
            -> validation
    """

    def __init__(
        self,
        llm: Any = None,
        tools: ToolSource = None,
        memory: Any = None,
        context_manager: Any = None,
        min_score: int = 0,
        model_manager: Any = None,
        patch_pipeline: Any = None,  # <-- AJOUT
    ):
        self.llm = llm
        self.tools = self._normalize_tools(
            tools
        )
        self.memory = memory
        self.context_manager = context_manager
        self.min_score = min_score
        self.model_manager = model_manager
        self.patch_pipeline = patch_pipeline  # <-- AJOUT

        self.default_temperature = 0.2

        self.router = ModelRouter(
            model_manager
        )

        self._lazy_cache: dict[str, LazyLLM] = {}

        self._llm_cache: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_tools(
        tools: ToolSource,
    ) -> Dict[str, Any]:
        """
        Normalise la source de tools en dictionnaire.
        """

        if tools is None:
            return {}

        if isinstance(
            tools,
            ToolRegistry,
        ):
            return tools.tools

        return tools

    def _llm_for(
        self,
        role: str,
    ) -> Any:
        """
        Sélectionne le modèle correspondant au rôle.

        Retourne un LazyLLM (proxy) qui ne charge le modèle réel
        qu'à la première utilisation — évite de saturer la VRAM
        au build_orchestrator.
        """
        # Fallback : pas de manager → LLM injecté (tests, usage direct)
        if self.model_manager is None:
            llm = self.llm
            if llm is None:
                logger.warning(
                    "⚠️ [AgentFactory] No LLM for role '%s'", role
                )
            return llm

        # Cache : 1 proxy par rôle, partagé entre tous les agents
        if role not in self._lazy_cache:
            try:
                config = self.model_manager.get_config_for_role(role)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "⚠️ [AgentFactory] Cannot resolve config for role "
                    "'%s': %s — falling back to eager router",
                    role,
                    exc,
                )
                # Fallback dégradé : ancien comportement
                return self.router.for_role(role)

            self._lazy_cache[role] = LazyLLM(
                role=role,
                manager=self.model_manager,
                config=config,
            )
            logger.info(
                "🔍 [AgentFactory] Created LazyLLM proxy for role '%s'",
                role,
            )

        return self._lazy_cache[role]

    # ------------------------------------------------------------------
    # ANALYSIS
    # ------------------------------------------------------------------

    def create_analysis(
        self,
    ) -> AnalysisAgent:
        """
        Crée exclusivement l'AnalysisAgent.

        Aucun fallback vers PlannerAgent ou ArchitectAgent.
        """

        llm = self._llm_for(
            "analysis"
        )

        logger.info(
            "🔍 [AgentFactory] Creating AnalysisAgent with model: %s",
            getattr(
                llm,
                "model_name",
                llm,
            ),
        )

        return AnalysisAgent(
            llm=llm,
            tools=self.tools,
            memory=self.memory,
        )

    # ------------------------------------------------------------------
    # PLANNER
    # ------------------------------------------------------------------

    def create_planner(
        self,
    ) -> PlannerAgent:
        return PlannerAgent(
            llm=self._llm_for(
                "planner"
            ),
            tools=self.tools,
            memory=self.memory,
            context_manager=self.context_manager,
        )

    # ------------------------------------------------------------------
    # CODING
    # ------------------------------------------------------------------

    def create_coding(
        self,
    ) -> CodingAgent:
        return CodingAgent(
            llm=self._llm_for(
                "coding"
            ),
            tools=self.tools,
            memory=self.memory,
            context_manager=self.context_manager,
        )

    # ------------------------------------------------------------------
    # DEBUGGER
    # ------------------------------------------------------------------

    def create_debugger(
        self,
    ) -> DebuggerAgent:
        return DebuggerAgent(
            llm=self._llm_for(
                "debugger"
            ),
            tools=self.tools,
            memory=self.memory,
        )

    # ------------------------------------------------------------------
    # REVIEWER
    # ------------------------------------------------------------------

    def create_reviewer(
        self,
    ) -> ReviewerAgent:
        return ReviewerAgent(
            llm=self._llm_for(
                "reviewer"
            ),
            tools=self.tools,
            memory=self.memory,
        )

    # ------------------------------------------------------------------
    # REVIEWER STRICT
    # ------------------------------------------------------------------

    def create_reviewer_strict(
        self,
    ) -> ReviewerStrictAgent:
        """
        Le ReviewerStrict partage le LLM du Reviewer.

        Motivation (Phase 5) :
        Sur GPU 12 GB, on ne peut pas charger 2 instances
        llama_cpp simultanément. On réutilise donc la même
        instance que le ReviewerAgent (même rôle 'reviewer').
        """
        return ReviewerStrictAgent(
            llm=self._llm_for(
                "reviewer"
            ),
            tools=self.tools,
            memory=self.memory,
        )

    # ------------------------------------------------------------------
    # ARCHITECT
    # ------------------------------------------------------------------

    def create_architect(
        self,
    ) -> ArchitectAgent:
        llm = self._llm_for(
            "architect"
        )

        logger.info(
            "🔍 [AgentFactory] Creating ArchitectAgent with model: %s",
            getattr(
                llm,
                "model_name",
                llm,
            ),
        )

        return ArchitectAgent(
            llm=llm,
            tools=self.tools,
            memory=self.memory,
            context_manager=self.context_manager,
        )

    # ------------------------------------------------------------------
    # CREATE ALL
    # ------------------------------------------------------------------

    def create_all(
        self,
    ) -> Dict[str, Any]:
        """
        Crée tous les agents.

        L'AnalysisAgent est explicitement séparé du PlannerAgent.
        """

        return {
            "planner": self.create_planner(),
            "analysis": self.create_analysis(),
            "coding": self.create_coding(),
            "debugger": self.create_debugger(),
            "reviewer": self.create_reviewer(),
            "reviewer_strict": (
                self.create_reviewer_strict()
            ),
            "architect": self.create_architect(),
        }
