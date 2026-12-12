# agents/orchestrator/base.py

# pylint: disable=too-many-public-methods

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from forgecode.core.config import RUNTIME_SETTINGS, get_settings
from forgecode.core.logger import LoggerManager

from forgecode.agents.orchestrator.planner_flow import handle_planner_flow
from forgecode.agents.orchestrator.startup_validator import StartupValidator
from forgecode.agents.orchestrator.events.bus import AgentEventBus

from .components import OrchestratorComponents
from .config import OrchestratorConfig
from .meta import default_meta, normalize_meta
from .patch_store import PatchStore
from .state import AutonomousState
from forgecode.agents.core.base_agent import AgentContext

# Après les imports existants
from collections.abc import AsyncIterator

from forgecode.core.agent.types import LoopResult

from forgecode.core.events.payloads import (
    LoopEvent,
    LoopStarted,
    PlanGenerated,
    StepCompleted,
    PatchProposed,
    EvaluationCompleted,
    LoopCompleted,
)

# Logger module-level : utilisé par le garde-fou de run_controlled
# (doit rester robuste même si l'orchestrateur est partiellement
#  initialisé — cf. tests unitaires).
_logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    Orchestrateur v2.

    Façade légère qui compose :
        - config     : OrchestratorConfig (dataclass)
        - state      : AutonomousState (état persistant)
        - patches    : PatchStore (stockage persistant)
        - components : OrchestratorComponents (agents + tools)

    Responsabilités :
        - orchestration du planner flow
        - point d'entrée public (handle / handle_with_meta)
        - boucle ReAct
        - contrôle du parallélisme
    """

    def __init__(
        self,
        config: OrchestratorConfig | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Deux modes d'initialisation :

        1. Moderne :  AgentOrchestrator(config=OrchestratorConfig(...))
        2. Compat   :  AgentOrchestrator(llm=..., tools=..., memory=...)
        """
        if config is None and kwargs:
            config = OrchestratorConfig(**kwargs)

        # Logger d'instance (compat : utilisé par certains composants)
        self.logger = LoggerManager.get_logger(
            self.__class__.__name__
        )
        self.logger.info("🔍 Initializing AgentOrchestrator")

        # Configuration
        self.config = config or OrchestratorConfig()
        self.runtime_settings: dict[str, Any] = RUNTIME_SETTINGS or {}
        self.settings = get_settings()

        # Startup
        StartupValidator().validate()

        # Composants (agents, tools, pipelines)
        self.components = OrchestratorComponents(
            config=self.config,
            runtime_settings=self.runtime_settings,
        )

        # État & stockage
        self.state = AutonomousState()
        self.patches = PatchStore(
            workspace_root=self.components.context_manager.workspace_root
        )

        # Parallélisme
        self.parallel_semaphore = asyncio.Semaphore(
            self._resolve_max_parallel()
        )
        # Garde-fou anti-réentrance (voir run_controlled)
        self._semaphore_owner: Any | None = None

        # Injection de l'orchestrateur dans le context factory
        self.components.context_factory.set_orchestrator(self)

        self.logger.info("🔍 AgentOrchestrator initialized")

        # ------------------------------------------------------------------
    # Autonomous entry point (D34.3)
    # ------------------------------------------------------------------

    def build_autonomous_context(self, objective: str) -> AgentContext:
        """Construit un contexte pour :class:`AutonomousLoop` (D34.3-01).

        Le contexte autonome est plus simple que le contexte ReAct :
        pas de tools à charger, pas de mémoire court-terme. Juste
        l'objectif et un état vide.

        Args:
            objective: L'objectif utilisateur, verbatim.

        Returns:
            Un :class:`AgentContext` minimal consommable par
            :func:`autonomous_bridge.run_autonomous_iteration` via
            ``ctx.user_input``.
        """
        return AgentContext(
            user_input=objective,
            history=[],
            workspace_root=self.config.workspace_root,
            metadata={},
        )

    async def run_autonomous(
        self,
        objective: str,
        workspace: Path,
        budget: Any = None,
    ) -> Any:
        """Point d'entrée public pour :class:`AutonomousLoop` (D34.3-02).

        D34.3-05 : le LLM est résolu par le bridge (via
        ``_resolve_planner_llm``), pas ici. Le planner passé à
        ``AutonomousLoop`` est un legacy (D34.1-01 : non utilisé).

        Args:
            objective: L'objectif utilisateur, verbatim.
            workspace: Racine du projet.
            budget: Limites anti-boucle-infinie (``Budget``). ``None``
                → ``Budget()`` par défaut (10 iter, 600 s, 100k tokens).

        Returns:
            Un :class:`LoopResult` immuable.

        Raises:
            ValueError: si ``objective`` est vide ou ``workspace``
                n'est pas un répertoire.
        """
        from forgecode.core.agent.autonomous_loop import (
            AutonomousLoop,
            Budget,
        )
        from forgecode.core.planning.autonomous_planner import (
            AutonomousPlanner,
        )

        if not objective or not objective.strip():
            raise ValueError("objective must be a non-empty string")
        if not workspace.is_dir():
            raise ValueError(f"workspace is not a directory: {workspace}")

        # Planner legacy (non utilisé par le bridge, D34.1-01)
        planner = AutonomousPlanner(
            llm=self.config.llm,
            memory=self.components.procedural_memory,
            recall_k=3,
        )

        loop = AutonomousLoop(
            planner=planner,
            evaluator=None,  # type: ignore[arg-type]
            memory=self.components.procedural_memory,
            orchestrator=self,
            budget=budget or Budget(),
        )

        return await loop.run(objective, workspace)

    async def run_auto(
        self,
        objective: str,
        workspace: Path,
        budget: Any = None,
    ) -> Any:
        """Boucle autonome SANS évaluateur sémantique (mode auto).

        Diffère de :meth:`run_autonomous` par :
        - pas de ``SemanticEvaluator`` (donc pas de révision sur verdict)
        - s'arrête dès que l'exécution est approuvée

        Utilise :class:`AutonomousLoop` avec un :class:`NullEvaluator`
        (no-op) pour que le bridge s'exécute sans gate sémantique.

        Args:
            objective: L'objectif utilisateur, verbatim.
            workspace: Racine du projet.
            budget: Limites anti-boucle-infinie (``Budget``). ``None``
                → ``Budget()`` par défaut.

        Returns:
            Un :class:`LoopResult` immuable.

        Raises:
            ValueError: si ``objective`` est vide ou ``workspace``
                n'est pas un répertoire.
        """
        from forgecode.core.agent.autonomous_loop import (
            AutonomousLoop,
            Budget,
        )
        from forgecode.core.planning.autonomous_planner import (
            AutonomousPlanner,
        )
        from forgecode.core.planning.evaluators import NullEvaluator

        if not objective or not objective.strip():
            raise ValueError("objective must be a non-empty string")
        if not workspace.is_dir():
            raise ValueError(f"workspace is not a directory: {workspace}")

        planner = AutonomousPlanner(
            llm=self.config.llm,
            memory=self.components.procedural_memory,
            recall_k=3,
        )

        loop = AutonomousLoop(
            planner=planner,
            evaluator=NullEvaluator(),  # ← pas d'évaluation sémantique
            memory=self.components.procedural_memory,
            orchestrator=self,
            budget=budget or Budget(),
        )

        return await loop.run(objective, workspace)

    async def run_react(
        self,
        objective: str,
        workspace: Path,
        budget: Any = None,
    ) -> Any:
        """Boucle ReAct headless avec budget et émission d'événements.

        Diffère de :meth:`react_loop` par :
        - budget anti-boucle-infinie (``Budget``)
        - retourne un :class:`LoopResult` immuable
        - émet les :class:`LoopEvent` sur le bus

        Args:
            objective: L'objectif utilisateur, verbatim.
            workspace: Racine du projet.
            budget: Limites anti-boucle-infinie (``Budget``). ``None``
                → ``Budget()`` par défaut.

        Returns:
            Un :class:`LoopResult` immuable.

        Raises:
            ValueError: si ``objective`` est vide ou ``workspace``
                n'est pas un répertoire.
        """
        from forgecode.core.agent.types import Budget

        self._validate_react_args(objective, workspace)
        budget = budget or Budget()
        ctx = self.build_autonomous_context(objective)
        # AgentContext.workspace_root est typé str (pas Path)
        ctx.workspace_root = str(workspace)

        iterations, final_satisfied, escalation_reason = (
            await self._consume_react_events(ctx, budget)
        )

        if not final_satisfied:
            await self._emit_react_escalation(
                objective, iterations, escalation_reason,
            )

        return LoopResult(
            objective=objective,
            iterations=iterations,
            final_satisfied=final_satisfied,
            escalation_reason=escalation_reason,
        )

    @staticmethod
    def _validate_react_args(
        objective: str,
        workspace: Path,
    ) -> None:
        """Valide les arguments de :meth:`run_react`."""
        if not objective or not objective.strip():
            raise ValueError("objective must be a non-empty string")
        if not workspace.is_dir():
            raise ValueError(f"workspace is not a directory: {workspace}")

    async def _consume_react_events(
        self,
        ctx: AgentContext,
        budget: Any,
    ) -> tuple[int, bool, str]:
        """Consomme les événements ReAct et retourne l'état final.

        Returns:
            ``(iterations, final_satisfied, escalation_reason)``
        """
        iterations = 0
        final_satisfied = False
        escalation_reason = ""

        try:
            async for event in self.react_loop_events(ctx):
                await self.event_bus.emit_loop(event)

                if isinstance(event, LoopCompleted):
                    return (
                        event.result.iterations,
                        event.result.final_satisfied,
                        event.result.escalation_reason,
                    )

                if isinstance(event, PlanGenerated):
                    iterations = event.iteration
                    if iterations >= budget.max_iterations:
                        return iterations, False, "max_iterations"
        except Exception as exc:  # noqa: BLE001
            self.logger.exception("run_react failed")
            return iterations, False, f"exception: {exc}"

        return iterations, final_satisfied, escalation_reason

    async def _emit_react_escalation(
        self,
        objective: str,
        iterations: int,
        escalation_reason: str,
    ) -> None:
        """Émet un ``LoopCompleted`` d'escalade si le run a échoué."""
        await self.event_bus.emit_loop(
            LoopCompleted(
                result=LoopResult(
                    objective=objective,
                    iterations=iterations,
                    final_satisfied=False,
                    escalation_reason=escalation_reason or "max_iterations",
                )
            )
        )

    # ------------------------------------------------------------------
    # PROPRIÉTÉS (façade vers les composants)
    # ------------------------------------------------------------------

    @property
    def llm(self) -> Any:
        return self.config.llm

    @property
    def tools(self) -> Any:
        return self.components.tools

    @property
    def memory(self) -> Any:
        return self.components.memory

    @property
    def context_manager(self) -> Any:
        return self.components.context_manager

    @property
    def agent_factory(self) -> Any:
        return self.components.agent_factory

    @property
    def context_factory(self) -> Any:
        return self.components.context_factory

    @property
    def agents(self) -> dict[str, Any]:
        return self.components.agents

    @property
    def patch_pipeline(self) -> Any:
        return self.components.patch_pipeline

    @property
    def backup_manager(self) -> Any:
        return self.components.backup_manager

    @property
    def model_manager(self) -> Any:
        return self.config.model_manager

    @property
    def min_score(self) -> int:
        return self.config.min_score

    @property
    def planner(self) -> Any:
        return self.components.agents["planner"]

    @property
    def analysis(self) -> Any:
        return self.components.agents["analysis"]

    @property
    def coding(self) -> Any:
        return self.components.agents["coding"]

    @property
    def debugger(self) -> Any:
        return self.components.agents["debugger"]

    @property
    def reviewer(self) -> Any:
        return self.components.agents["reviewer"]

    @property
    def reviewer_strict(self) -> Any:
        return self.components.agents["reviewer_strict"]

    @property
    def architect(self) -> Any:
        return self.components.agents["architect"]

    # ------------------------------------------------------------------
    # PROPRIÉTÉS DE COMPATIBILITÉ (accès externes existants)
    # ------------------------------------------------------------------
    # Ces propriétés permettent au reste du code (planner_flow,
    # iteration_loop) de continuer à lire `orch._failure_history`,
    # `orch._retry_count`, `orch._is_retry`, `orch._last_generated_patch`
    # sans avoir à les modifier.

    @property
    def _failure_history(self) -> list[dict[str, Any]]:
        return self.state.failure_history

    @property
    def _is_retry(self) -> bool:
        return self.state.is_retry

    @property
    def _retry_count(self) -> int:
        return self.state.retry_count

    @property
    def _last_generated_patch(self) -> dict[str, Any] | None:
        return self.patches.get()

    @property
    def event_bus(self) -> AgentEventBus:
        """Bus d'événements pour l'observabilité UI/télémétrie."""
        return self.components.event_bus

    # ------------------------------------------------------------------
    # CONFIG HELPERS
    # ------------------------------------------------------------------

    def _resolve_max_parallel(self) -> int:
        performance = self.runtime_settings.get("performance", {})
        return int(performance.get("max_parallel_agents", 1))

    # ------------------------------------------------------------------
    # DEBUG HELPERS
    # ------------------------------------------------------------------

    @staticmethod
    def _truncate_debug(
        value: Any,
        max_chars: int = 500,
    ) -> str:
        """
        Tronque une valeur pour le logging debug.

        Évite de logger des JSON de plusieurs kilo-octets
        (metadata, plans, résultats volumineux).
        """
        s = repr(value)
        if len(s) <= max_chars:
            return s
        return f"{s[:max_chars]}... (truncated, {len(s)} chars total)"

    # ------------------------------------------------------------------
    # ÉTAT AUTONOME (façade)
    # ------------------------------------------------------------------

    def get_failure_history(self) -> list[dict[str, Any]]:
        return self.state.get_failure_history()

    def record_failure(
        self,
        plan: str,
        error: str,
        issues: list[str],
    ) -> None:
        self.state.record_failure(plan, error, issues)

    def record_success(self) -> None:
        self.state.record_success()

    def get_failure_context(self) -> str:
        return self.state.build_failure_context()

    def inject_autonomous_state(self, ctx: Any) -> None:
        self.state.inject_into(ctx)

    # ------------------------------------------------------------------
    # PATCH STORE (façade)
    # ------------------------------------------------------------------

    def set_last_patch(self, patch: dict[str, Any]) -> None:
        self.patches.set(patch)

    def get_last_patch(self) -> dict[str, Any] | None:
        return self.patches.get()

    def has_patch_for(self, path: str) -> bool:
        return self.patches.has_patch_for(path)

    def clear_last_patch(self) -> None:
        self.patches.clear()

    # ------------------------------------------------------------------
    # META (façade)
    # ------------------------------------------------------------------

    @staticmethod
    def _default_meta() -> dict[str, Any]:
        return default_meta()

    @classmethod
    def _normalize_meta(cls, meta: Any) -> dict[str, Any]:
        return normalize_meta(meta)

    # ------------------------------------------------------------------
    # MAIN
    # ------------------------------------------------------------------

    async def handle_with_meta(
        self,
        ctx: Any,
    ) -> tuple[Any, dict[str, Any]]:
        """Traite une requête et retourne (résultat, méta)."""
        self.inject_autonomous_state(ctx)

        self.logger.info(
            "🔍 Handling request with meta: %r",
            ctx.user_input,
        )

        # ----------------------------------------------------------------
        # COMMANDES LOCALES
        # ----------------------------------------------------------------
        # Ces commandes sont purement locales (CLI / session) :
        # elles NE doivent PAS être interprétées par le LLM,
        # qui inventerait un plan destructeur (ex: `rm -rf *`).
        # ----------------------------------------------------------------
        local_commands = {
            "/help",
            "/clear",
            "/reset",
            "/exit",
            "/files",
            "/context",
            "/models",
            "/memory",
            "/plan",
        }

        user_input = (
            ctx.user_input
            if isinstance(ctx.user_input, str)
            else ""
        )

        if user_input.strip() in local_commands:
            cmd = user_input.strip()
            self.logger.info(
                "🔍 Local command %s intercepted — not routed to planner",
                cmd,
            )
            return (
                {
                    "success": True,
                    "output": f"Local command {cmd} acknowledged.",
                    "metadata": {"local_command": cmd},
                },
                {
                    "local_command": True,
                    "command": cmd,
                    "timeline": [],
                    "errors_detected": 0,
                },
            )

        # ----------------------------------------------------------------

        performance = self.runtime_settings.get("performance", {})
        ctx.max_context_tokens = int(
            performance.get("max_context_tokens", 4096)
        )

        result, raw_meta = await handle_planner_flow(self, ctx)

        meta = self._normalize_meta(raw_meta)

        if self.settings.debug:
            # Tronqué pour éviter de logger des JSON de plusieurs ko.
            self.logger.debug(
                "🔧 [DEBUG] ORCHESTRATOR RESULT: %s",
                self._truncate_debug(result),
            )
            self.logger.debug(
                "🔧 [DEBUG] ORCHESTRATOR META: %s",
                self._truncate_debug(meta),
            )

        return result, meta

    async def handle(
        self,
        user_input: Any,
        history: Any = None,
    ) -> Any:
        """Point d'entrée public simplifié."""
        ctx = (
            user_input
            if hasattr(user_input, "user_input")
            else self.context_factory.create(user_input, history)
        )

        self.logger.info(
            "🔍 Handling request: %r", ctx.user_input
        )

        result, _meta = await self.handle_with_meta(ctx)

        self.logger.info("🔍 Request handled successfully")
        return result

    # ------------------------------------------------------------------
    # REACT MULTI-AGENT (générateur + wrapper rétrocompat)
    # ------------------------------------------------------------------

    async def react_loop_events(
        self,
        ctx: Any,
    ) -> AsyncIterator[LoopEvent]:
        """Boucle ReAct instrumentée — yield des :class:`LoopEvent`.

        Version générateur de :meth:`react_loop`. Permet aux appelants
        (ex: ``run_react`` dans la TUI) de consommer les événements
        au fil de l'eau pour les publier sur le bus.

        Sémantique identique à :meth:`react_loop` :
        ``Planner → Coding → Reviewer → Debugger (si besoin)``,
        arrêt dès que le reviewer approuve.

        Yields:
            ``LoopStarted``, ``PlanGenerated``, ``StepCompleted``,
            ``EvaluationCompleted``, ``PatchProposed``, ``LoopCompleted``.

        Note:
            Cette méthode ne gère **pas** le budget. Un appelant qui
            veut un budget doit wrapper la consommation (voir
            ``run_react``).
        """
        from forgecode.core.agent.types import Budget

        step = 0

        yield LoopStarted(
            objective=getattr(ctx, "user_input", "") or "",
            budget=Budget(),
        )

        while True:
            step += 1
            self.logger.info("🔍 [ReAct] Step %d", step)

            # --- Planner ---
            plan = await self.planner.run(ctx)
            ctx.data["plan"] = plan
            yield PlanGenerated(plan=plan, iteration=step)

            # --- Coding ---
            result = await self.coding.run(ctx)
            ctx.data["result"] = result
            yield StepCompleted(
                step_id=step,
                success=True,
                output_summary=self._truncate_debug(result, 200),
            )

            # --- Reviewer ---
            verdict = await self.reviewer.run(ctx)
            ctx.data["verdict"] = verdict

            approved = verdict.get("verdict") == "approve"
            yield EvaluationCompleted(
                satisfied=approved,
                reason=verdict.get("verdict", "unknown"),
                confidence=float(verdict.get("confidence", 0.0)),
            )

            if approved:
                break

            # --- Debugger (fix) ---
            fix = await self.debugger.run(ctx)
            ctx.data["fix"] = fix
            if hasattr(ctx, "apply_fix"):
                ctx.apply_fix(fix)
            yield PatchProposed(
                path=str(getattr(fix, "path", "?")),
                diff_summary=self._truncate_debug(fix, 200),
            )

        yield LoopCompleted(
            result=LoopResult(
                objective=getattr(ctx, "user_input", "") or "",
                iterations=step,
                final_satisfied=True,
                escalation_reason="",
            )
        )

    async def react_loop(self, ctx: Any) -> Any:
        """Boucle ReAct multi-agent (API rétrocompatible).

        Wrapper de :meth:`react_loop_events` qui consomme le générateur
        et retourne le dernier résultat. **Comportement inchangé** par
        rapport à la version pré-refactor.

        Utilisez :meth:`react_loop_events` si vous avez besoin
        d'observer les événements (bus, TUI, télémétrie).
        """
        async for event in self.react_loop_events(ctx):
            if isinstance(event, LoopCompleted):
                return event.result
        return None

    # ------------------------------------------------------------------
    # PARALLÉLISME
    # ------------------------------------------------------------------

    async def run_controlled(self, coro: Any) -> Any:
        """
        Exécute une coroutine sous contrôle du parallélisme.

        RÈGLE CRITIQUE
        --------------
        `asyncio.Semaphore` n'est PAS réentrant. Un SEUL niveau
        dans la pile d'appel doit acquérir ce sémaphore.

        Actuellement, ce niveau est le dispatcher, via :

            step_dispatcher.generic.dispatch_handler
                → step_dispatcher.runner.run_controlled
                    → orch.run_controlled(coro)   ← ICI

        Les handlers (`handle_command`, `handle_review_step`, etc.)
        et les tools en aval NE DOIVENT JAMAIS rappeler cette méthode,
        sous peine de DEADLOCK quand `max_parallel_agents == 1`.

        GARDE-FOU RUNTIME
        -----------------
        Depuis Phase 5, une détection de réentrance est active :
        si la tâche courante tient déjà le sémaphore, on log une
        erreur et on exécute directement la coroutine (au lieu de
        deadlocker silencieusement). Cela permet de :

            - ne PAS bloquer la production en cas de bug d'appel
            - tracer immédiatement les appelants fautifs (log ERROR)
            - converger vers un fix propre sans downtime

        Le log utilise un logger module-level (`_logger`) et non
        `self.logger`, pour rester robuste même si l'orchestrateur
        est partiellement initialisé (cas des tests unitaires).

        Voir aussi la docstring de `StepDispatcher` pour la règle
        complète côté dispatcher.
        """
        if coro is None:
            return None

        current = asyncio.current_task()

        # Détection de réentrance : le sémaphore a déjà été acquis
        # par cette même tâche. C'est un BUG d'appel (cf. docstring).
        if getattr(self, "_semaphore_owner", None) is current:
            _logger.error(
                "🚨 [ORCH] run_controlled réentrant détecté ! "
                "La tâche %s tient déjà parallel_semaphore. "
                "Exécution directe pour éviter le deadlock. "
                "Corriger l'appelant (voir docstring de run_controlled).",
                getattr(current, "get_name", lambda: "?")()
                if current else "?",
            )
            return await coro

        async with self.parallel_semaphore:
            self._semaphore_owner = current
            try:
                return await coro
            finally:
                self._semaphore_owner = None
