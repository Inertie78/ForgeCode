# core/agent/autonomous_loop.py

"""AutonomousLoop — boucle agent complète objective-level (bloc 34).

La boucle est volontairement **thin** : elle délègue la planification,
l'exécution et l'évaluation au bridge existant (``autonomous_bridge``)
via ``run_iteration``, et n'ajoute que ce qui manque à ce dernier :

1. un **budget global** (itérations, secondes, tokens) ;
2. une **trace structurée** par itération (``plan_history`` /
   ``evaluation_history``) ;
3. l'**alimentation de la mémoire procédurale** (``remember`` sur
   succès uniquement) ;
4. une **escalade objective-level** distincte de l'escalade
   plan-level du bridge.

Cette séparation préserve la rétrocompatibilité stricte : ``flow.py``
reste l'entrée de l'ancien chemin, ``AutonomousLoop`` est l'entrée du
nouveau. Les deux consomment ``run_iteration`` (contrat stable).

Voir D34.1-01..10 dans ``docs/suivi/bloc_34/journal.md``.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from forgecode.agents.orchestrator.metadata import new_meta
from forgecode.agents.orchestrator.planner_flow.iteration import run_iteration
from forgecode.core.logger import LoggerManager
from forgecode.core.planning.autonomous_planner import AutonomousPlanner
from forgecode.core.planning.evaluation import EvaluationResult
from forgecode.core.planning.plan import Plan
from forgecode.core.planning.semantic_evaluator import SemanticEvaluator
from forgecode.memory.plan_record import (
    PlanRecord,
    PlanRecordError,
    now_utc_iso,
)
from forgecode.memory.procedural import (
    ProceduralMemory,
    ProceduralMemoryError,
    compute_fingerprint,
)


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# Estimation des tokens (D34.1-03)
# ---------------------------------------------------------------------------

# Ratio caractères → tokens pour un modèle type Llama/Mistral.
# C'est une estimation standard (~±20 % de précision), suffisante pour
# un budget anti-boucle-infinie.
_CHARS_PER_TOKEN = 4


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Budget:
    """Limites anti-boucle-infinie pour :class:`AutonomousLoop`.

    Les trois limites sont **conjointes** : la première atteinte
    arrête la boucle. Ce sont des **bornes supérieures**, pas des
    objectifs — la boucle peut terminer avant.

    Attributes:
        max_iterations: Nombre maximum d'itérations objective-level.
            Une itération = un essai de plan complet (avec ses
            révisions internes gérées par le bridge).
        max_seconds: Durée maximale en secondes (horloge murale,
            mesurée via ``time.monotonic``).
        max_tokens: Nombre maximum de tokens LLM consommés. Compté
            exactement si le bridge expose ``usage``, estimé sinon
            (D34.1-03).
    """

    max_iterations: int = 10
    max_seconds: int = 600
    max_tokens: int = 100_000

    def __post_init__(self) -> None:
        """Valide les invariants du budget."""
        if self.max_iterations < 1:
            raise ValueError(
                f"max_iterations must be >= 1, got {self.max_iterations}"
            )
        if self.max_seconds < 1:
            raise ValueError(
                f"max_seconds must be >= 1, got {self.max_seconds}"
            )
        if self.max_tokens < 1:
            raise ValueError(
                f"max_tokens must be >= 1, got {self.max_tokens}"
            )


# ---------------------------------------------------------------------------
# LoopResult
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LoopResult:
    """Résultat immuable d'une exécution d':class:`AutonomousLoop`.

    Attributes:
        objective: L'objectif initial, verbatim.
        iterations: Nombre d'itérations réellement effectuées
            (peut être < ``budget.max_iterations`` si la boucle
            a terminé plus tôt).
        final_satisfied: ``True`` si une itération a produit un
            verdict ``satisfied=True``, ``False`` sinon.
        plan_history: Plans produits, dans l'ordre. Tuple pour
            l'immuabilité (D34.1-04).
        evaluation_history: Verdicts produits, dans l'ordre. Même
            longueur que ``plan_history`` sauf si une itération
            a échoué avant l'évaluation.
        escalation_reason: Raison de l'escalade si
            ``final_satisfied=False``. Chaîne vide si satisfait.
    """

    objective: str
    iterations: int
    final_satisfied: bool
    plan_history: tuple[Plan, ...] = field(default_factory=tuple)
    evaluation_history: tuple[EvaluationResult, ...] = field(
        default_factory=tuple
    )
    escalation_reason: str = ""


# ---------------------------------------------------------------------------
# AutonomousLoop
# ---------------------------------------------------------------------------


class AutonomousLoop:
    """Boucle agent objective-level : ``plan → act → evaluate × N``.

    La boucle est **stateless** entre deux ``run()`` : chaque appel
    repart d'un budget neuf. C'est volontaire — un ``AutonomousLoop``
    partagé entre deux objectifs n'aurait aucun sens.

    Args:
        planner: Le planificateur (bloc 31). Conservé pour
            d'éventuelles extensions, mais **non utilisé** dans
            ``run()`` : c'est le bridge qui l'appelle.
        evaluator: L'évaluateur (bloc 32). Idem.
        memory: La mémoire procédurale (bloc 33b). **Utilisée**
            pour mémoriser les succès (D34.1-06).
        orchestrator: L'orchestrateur (bloc 31/32). Fournit
            ``llm``, ``config``, ``state`` et la méthode
            ``build_autonomous_context``.
        budget: Les limites (D34.1-01). Peut être partagé entre
            plusieurs ``run()`` si figé.
    """

    def __init__(
        self,
        planner: AutonomousPlanner,
        evaluator: SemanticEvaluator,
        memory: ProceduralMemory,
        orchestrator: Any,
        budget: Budget,
    ) -> None:
        self._planner = planner
        self._evaluator = evaluator
        self._memory = memory
        self._orchestrator = orchestrator
        self._budget = budget

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run(self, objective: str, workspace: Path) -> LoopResult:
        """Exécute la boucle agent jusqu'à satisfaction ou budget épuisé.

        Args:
            objective: L'objectif utilisateur, verbatim.
            workspace: Racine du projet. Passée au bridge et à la
                mémoire (D43).

        Returns:
            Un :class:`LoopResult` immuable. ``final_satisfied``
            indique si l'objectif a été atteint ; ``escalation_reason``
            indique pourquoi sinon.
        """
        self._validate_run_args(objective, workspace)
        logger.info(
            "🤖 [AutonomousLoop] start objective=%r budget=%s",
            objective[:80],
            self._budget,
        )
        ctx = self._orchestrator.build_autonomous_context(objective)
        return await self._loop_body(objective, workspace, ctx)

    @staticmethod
    def _validate_run_args(objective: str, workspace: Path) -> None:
        """Valide les arguments de ``run``."""
        if not objective or not objective.strip():
            raise ValueError("objective must be a non-empty string")
        if not workspace.is_dir():
            raise ValueError(f"workspace is not a directory: {workspace}")

    async def _loop_body(
        self,
        objective: str,
        workspace: Path,
        ctx: Any,
    ) -> LoopResult:
        """Corps de la boucle, isolé pour réduire la complexité de ``run``."""
        start = time.monotonic()
        plan_history: list[Plan] = []
        evaluation_history: list[EvaluationResult] = []
        tokens_used = 0
        final_satisfied = False
        escalation_reason = ""
        iteration = 0

        for iteration in range(1, self._budget.max_iterations + 1):
            meta = new_meta()
            plan, evaluation = await self._run_single_iteration(
                ctx, iteration, meta
            )
            plan_history, evaluation_history = self._append_history(
                plan, evaluation, plan_history, evaluation_history
            )
            tokens_used += self._count_tokens(meta)

            bridge_escalation = meta.get("escalation")
            if bridge_escalation:
                escalation_reason = self._bridge_escalation_reason(
                    bridge_escalation
                )
                break

            if evaluation is not None and evaluation.satisfied:
                final_satisfied = True
                await self._maybe_remember(
                    objective, plan, evaluation, workspace
                )
                logger.info(
                    "✅ [AutonomousLoop] satisfied at iteration=%d "
                    "(confidence=%.2f)",
                    iteration,
                    evaluation.confidence,
                )
                break

            reason = self._check_budget(iteration, start, tokens_used)
            if reason is not None:
                escalation_reason = reason
                break

        return LoopResult(
            objective=objective,
            iterations=iteration,
            final_satisfied=final_satisfied,
            plan_history=tuple(plan_history),
            evaluation_history=tuple(evaluation_history),
            escalation_reason=escalation_reason,
        )

    async def _run_single_iteration(
        self, ctx: Any, iteration: int, meta: dict[str, Any]
    ) -> tuple[Plan | None, EvaluationResult | None]:
        """Exécute une itération bridge-level et extrait plan/évaluation (D34.1-02)."""
        logger.debug(
            "🤖 [AutonomousLoop] iteration=%d/%d",
            iteration,
            self._budget.max_iterations,
        )
        status, _value = await run_iteration(
            self._orchestrator, ctx, iteration, meta
        )
        logger.debug("🔀 [AutonomousLoop] bridge status=%s", status)
        plan = meta.get("plan")
        evaluation = meta.get("evaluation")
        return (
            plan if isinstance(plan, Plan) else None,
            evaluation if isinstance(evaluation, EvaluationResult) else None,
        )

    @staticmethod
    def _append_history(
        plan: Plan | None,
        evaluation: EvaluationResult | None,
        plan_history: list[Plan],
        evaluation_history: list[EvaluationResult],
    ) -> tuple[list[Plan], list[EvaluationResult]]:
        """Ajoute plan/évaluation aux historiques si présents."""
        if plan is not None:
            plan_history.append(plan)
        if evaluation is not None:
            evaluation_history.append(evaluation)
        return plan_history, evaluation_history

    @staticmethod
    def _bridge_escalation_reason(bridge_escalation: dict[str, Any]) -> str:
        """Extrait la raison d'escalade du bridge (D34.1-07)."""
        reason = bridge_escalation.get("reason") or "bridge_escalation"
        logger.warning(
            "🚨 [AutonomousLoop] bridge escalated: %s", reason
        )
        return reason

    async def _maybe_remember(
        self,
        objective: str,
        plan: Plan | None,
        evaluation: EvaluationResult,
        workspace: Path,
    ) -> None:
        """Mémorise le succès si un plan est présent (D34.1-06)."""
        if plan is not None:
            await self._remember_success(
                objective, plan, evaluation, workspace
            )

    def _check_budget(
        self,
        iteration: int,
        start: float,
        tokens_used: int,
    ) -> str | None:
        """Retourne la raison d'escalade si budget épuisé, ``None`` sinon."""
        elapsed = time.monotonic() - start
        if self._should_continue(
            iteration=iteration,
            elapsed_seconds=elapsed,
            tokens_used=tokens_used,
        ):
            return None
        reason = self._budget_reason(
            iteration=iteration,
            elapsed_seconds=elapsed,
            tokens_used=tokens_used,
        )
        logger.warning(
            "⏱️ [AutonomousLoop] budget exhausted: %s", reason
        )
        return reason

    # ------------------------------------------------------------------
    # Budget guard (pure, testable)
    # ------------------------------------------------------------------

    def _should_continue(
        self,
        *,
        iteration: int,
        elapsed_seconds: float,
        tokens_used: int,
    ) -> bool:
        """Retourne ``True`` si la boucle peut continuer.

        **Pure** : ne mute aucun état, ne lit aucune horloge. Toutes
        les métriques sont passées en argument (D34.1-05), ce qui
        permet de tester les 3 limites indépendamment du temps réel.

        Args:
            iteration: Numéro d'itération qui vient de terminer
                (1-indexed).
            elapsed_seconds: Temps écoulé depuis le début du
                ``run()``.
            tokens_used: Tokens LLM consommés depuis le début.

        Returns:
            ``False`` si **au moins une** limite est atteinte,
            ``True`` sinon.
        """
        if iteration >= self._budget.max_iterations:
            return False
        if elapsed_seconds >= self._budget.max_seconds:
            return False
        if tokens_used >= self._budget.max_tokens:
            return False
        return True

    def _budget_reason(
        self,
        *,
        iteration: int,
        elapsed_seconds: float,
        tokens_used: int,
    ) -> str:
        """Retourne la raison (une seule) pour laquelle le budget a
        été épuisé.

        Priorité : itérations > temps > tokens. Choix arbitraire mais
        déterministe, ce qui rend les tests prévisibles quand
        plusieurs limites sont atteintes simultanément.
        """
        if iteration >= self._budget.max_iterations:
            return "max_iterations_exceeded"
        if elapsed_seconds >= self._budget.max_seconds:
            return "max_seconds_exceeded"
        return "max_tokens_exceeded"

    # ------------------------------------------------------------------
    # Token counting (D34.1-03)
    # ------------------------------------------------------------------

    def _count_tokens(self, meta: dict[str, Any]) -> int:
        """Compte les tokens d'une itération.

        Deux sources, par ordre de priorité :

        1. ``meta["token_usage"]`` : compteur exact posé par un
           futur wrapper LLM (``TokenCountingLLM``). C'est la source
           **fiable**.
        2. Estimation via ``len(text) // _CHARS_PER_TOKEN`` sur les
           champs ``prompt`` et ``response`` du ``meta``. C'est la
           source **de secours** (~±20 % de précision).

        Args:
            meta: Métadonnées de l'itération, après ``run_iteration``.

        Returns:
            Le nombre de tokens consommés (>= 0).
        """
        exact = meta.get("token_usage")
        if isinstance(exact, int) and exact >= 0:
            return exact

        estimated = 0
        for key in ("prompt", "response"):
            text = meta.get(key)
            if isinstance(text, str):
                estimated += len(text) // _CHARS_PER_TOKEN
        return estimated

    # ------------------------------------------------------------------
    # Memory (D34.1-06, D34.1-08, D34.1-09)
    # ------------------------------------------------------------------

    async def _remember_success(
        self,
        objective: str,
        plan: Plan,
        evaluation: EvaluationResult,
        workspace: Path,
    ) -> None:
        """Mémorise un succès dans la mémoire procédurale.

        **Uniquement** appelé quand ``evaluation.satisfied is True``
        (D34.1-06). Mémoriser un échec polluerait ``recall`` (D40)
        avec des plans qui ne marchent pas.

        Construit un :class:`PlanRecord` complet (D34.1-08) :
        - ``objective`` : verbatim
        - ``plan`` : le plan exécuté
        - ``files_touched`` : tous les fichiers touchés par les
          steps (union dédupliquée, ordre stable)
        - ``outcome`` : ``"success"`` (D34.1-06 : succès uniquement)
        - ``project_fingerprint`` : calculé via
          ``compute_fingerprint(workspace)`` (D43 : l'appelant
          calcule, pas ``ProceduralMemory``)
        - ``timestamp`` : ISO 8601 UTC via ``now_utc_iso()`` (D34)

        Les erreurs de mémoire sont **absorbées** : un échec de
        ``remember`` ne doit **jamais** faire échouer la boucle.
        """
        if self._memory is None:
            logger.debug(
                "🧠 [AutonomousLoop] no procedural memory, "
                "skipping remember (D34.5-01)"
            )
            return
        try:
            fingerprint = compute_fingerprint(workspace)
            record = PlanRecord(
                objective=objective,
                plan=plan,
                files_touched=_collect_files_touched(plan),
                outcome="success",
                project_fingerprint=fingerprint,
                timestamp=now_utc_iso(),
            )
            await self._memory.remember(record)
            logger.debug(
                "🧠 [AutonomousLoop] remembered success for %r "
                "(fingerprint=%s)",
                objective[:60],
                fingerprint,
            )
        except ProceduralMemoryError as exc:
            # Erreur métier attendue (fingerprint impossible,
            # plan_json trop gros, store indisponible...).
            # Non-fatal : la boucle a réussi, on ne la casse pas.
            logger.warning(
                "🧠 [AutonomousLoop] memory.remember failed "
                "(non-fatal): %s",
                exc,
            )
        except PlanRecordError as exc:
            # Erreur de construction du PlanRecord (timestamp
            # invalide, etc.). C'est un bug — on loggue en
            # exception pour le voir dans les tests.
            logger.exception(
                "🧠 [AutonomousLoop] invalid PlanRecord (bug?): %s", exc
            )
        except Exception as exc:  # noqa: BLE001
            # Défense en profondeur : aucune exception mémoire ne
            # doit remonter. Si la signature de ``remember`` change,
            # on veut le voir dans les logs, pas dans la boucle.
            logger.exception(
                "🧠 [AutonomousLoop] unexpected memory error: %s", exc
            )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _collect_files_touched(plan: Plan) -> tuple[str, ...]:
    """Collecte l'union dédupliquée des ``files`` de toutes les steps.

    Ordre stable (première occurrence), pour que le ``PlanRecord``
    soit déterministe (utile pour les tests round-trip de la
    mémoire procédurale).

    Args:
        plan: Le plan exécuté.

    Returns:
        Tuple de chemins relatifs, sans doublon, ordre stable.
    """
    seen: set[str] = set()
    ordered: list[str] = []
    for step in plan.steps:
        for f in step.files:
            if f not in seen:
                seen.add(f)
                ordered.append(f)
    return tuple(ordered)


__all__ = ["AutonomousLoop", "Budget", "LoopResult"]
