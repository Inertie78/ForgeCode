# agents/orchestrator/planner_flow/flow.py

"""Flow principal du planner avec boucle de correction."""

from __future__ import annotations

import os

from typing import Any

from forgecode.core.logger import LoggerManager

from ..executor import execute_plan
from ..metadata import merge_meta, new_meta
from .constants import MAX_ITERATIONS
from .logging import log_template as _log
from .plan_validation import invalid_plan_meta, prepare_plan

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# Architect plan
# ---------------------------------------------------------------------------

async def _handle_architect_plan(
    orch,
    ctx,
    meta: dict[str, Any],
):
    """Exécute un plan d'architecture s'il est présent."""
    arch_plan = ctx.metadata.get("architect_plan")

    if not arch_plan:
        return None

    meta["architect_used"] = True  # Phase 5 — instrumentation

    meta["timeline"].append(
        _log(
            "PLANNER_ARCHITECT_DETECTED",
            "[Planner] Plan d'architecture détecté",
        )
    )

    result_arch, meta_arch = await execute_plan(orch, arch_plan, ctx)

    merge_meta(meta, meta_arch)

    return result_arch


# ---------------------------------------------------------------------------
# Plan generation
# ---------------------------------------------------------------------------

async def _generate_plan(
    orch,
    ctx,
    iteration: int,
    meta: dict[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Génère un plan via le PlannerAgent."""
    meta["timeline"].append(
        _log(
            "PLANNER_GENERATE_PLAN",
            f"[Planner] Génération du plan (iteration {iteration})",
            ITER=iteration,
        )
    )

    planner_agent = (
        orch.planner
        or orch.agent_factory.create_planner()
    )

    logger.debug(
        f"🔧 BEFORE planner.run: _failure_history = {orch._failure_history}"
    )
    plan = await planner_agent.run(ctx)
    logger.debug(
        f"🔧 AFTER planner.run: _failure_history = {orch._failure_history}"
    )

    if isinstance(plan, dict):
        return plan, None

    return None, invalid_plan_meta("[Planner] Plan non structuré")


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------

async def _execute_and_merge(
    orch,
    ctx,
    plan: dict[str, Any],
    meta: dict[str, Any],
):
    """Exécute un plan et fusionne les métadonnées."""
    result, meta_exec = await execute_plan(orch, plan, ctx)

    merge_meta(meta, meta_exec)

    return result, meta_exec

# ---------------------------------------------------------------------------
# Review auto-injection
# ---------------------------------------------------------------------------

def _plan_has_analysis_step(plan: dict[str, Any]) -> bool:
    """Vérifie si le plan contient un step analysis."""
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(s, dict) and s.get("type") == "analysis"
        for s in steps
    )

def _plan_has_review_step(plan: dict[str, Any]) -> bool:
    """Vérifie si le plan contient déjà un step review."""
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(s, dict) and s.get("type") == "review"
        for s in steps
    )


def _plan_has_edit_step(plan: dict[str, Any]) -> bool:
    """Vérifie si le plan contient au moins un step d'édition."""
    from ..executor.review.plan_analyzer import plan_has_edits
    return plan_has_edits(plan)


def _ensure_review_step(plan: dict[str, Any]) -> dict[str, Any]:
    """
    Injecte un step "review" AVANT le step "finish" si nécessaire.

    Désactivable via FORGECODE_DISABLE_AUTO_REVIEW=1.
    """

    if os.environ.get("FORGECODE_DISABLE_AUTO_REVIEW") == "1":
        return plan

    if not _plan_has_edit_step(plan):
        return plan

    if _plan_has_review_step(plan):
        return plan

    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return plan

    finish_index = None
    for i, step in enumerate(steps):
        if isinstance(step, dict) and step.get("type") == "finish":
            finish_index = i
            break

    new_steps = list(steps)
    review_step = {"type": "review"}

    if finish_index is not None:
        new_steps.insert(finish_index, review_step)
    else:
        new_steps.append(review_step)

    new_plan = dict(plan)
    new_plan["steps"] = new_steps

    logger.info(
        "🔍 [PLANNER_FLOW] Injected automatic review step "
        "before finish (plan has edits, no review present)"
    )

    return new_plan

# ---------------------------------------------------------------------------
# Review / debugger
# ---------------------------------------------------------------------------

def _handle_review(
    review_result: dict[str, Any] | None,
    ctx,
    meta: dict[str, Any],
):
    """Gère le résultat du reviewer."""
    if not review_result:
        return None

    if review_result.get("approve", False):
        meta["timeline"].append(
            _log(
                "PLANNER_REVIEW_APPROVED",
                "[PlannerFlow] Review approved → end",
            )
        )
        return "approved"

    meta["timeline"].append(
        _log(
            "PLANNER_REVIEW_REJECTED",
            "[PlannerFlow] Review rejected → new plan required",
        )
    )

    ctx.data["review_issues"] = review_result.get("issues", [])

    return "rejected"


def _handle_debug(
    debug_result: dict[str, Any] | None,
    ctx,
    meta: dict[str, Any],
):
    """Gère le résultat du debugger."""
    if not debug_result:
        return None

    if not debug_result.get("fix_required", False):
        return None

    ctx.data["debug_fix"] = debug_result.get("suggested_fix")

    meta["timeline"].append(
        _log(
            "PLANNER_DEBUG_FIX",
            "[PlannerFlow] Debugger fix → new plan required",
        )
    )

    return "fix_required"


def _handle_execution_result(
    result,
    meta_exec: dict[str, Any],
    ctx,
    meta: dict[str, Any],
):
    """
    Interprète le résultat de l'exécution.

    Priorité des états :

        1. tests échoués
        2. review rejetée
        3. debugger demandant une correction
        4. review approuvée
        5. continuation

    Un échec de test est toujours prioritaire sur une review
    approuvée. Le PlannerFlow ne peut donc jamais déclarer
    le plan approuvé si les tests sont en échec.
    """
    # TEST FAILURE
    if meta_exec.get("test_failed", False):
        meta["timeline"].append(
            _log(
                "PLANNER_TEST_FAILED",
                "[PlannerFlow] Tests failed → new plan required",
            )
        )
        return "rejected", None

    # REVIEW
    review_status = _handle_review(
        meta_exec.get("review_result"),
        ctx,
        meta,
    )

    if review_status is not None:
        return review_status, result

    # DEBUGGER
    debug_status = _handle_debug(
        meta_exec.get("debug_result"),
        ctx,
        meta,
    )

    if debug_status is not None:
        return debug_status, result

    # CONTINUE
    return "continue", result

# ---------------------------------------------------------------------------
# Architect trigger
# ---------------------------------------------------------------------------

ARCHITECT_COMPLEXITY_THRESHOLD = 8


def _plan_is_complex(plan: dict[str, Any]) -> bool:
    """
    Détermine si un plan est assez complexe pour justifier
    l'appel à l'ArchitectAgent.

    Critère : nombre de steps > ARCHITECT_COMPLEXITY_THRESHOLD.
    """
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return len(steps) > ARCHITECT_COMPLEXITY_THRESHOLD


async def _maybe_run_architect(
    orch: Any,
    ctx: Any,
    plan: dict[str, Any],
    meta: dict[str, Any],
) -> None:
    """
    Exécute l'architecte si le plan est complexe et si
    l'architecte n'a pas déjà été appelé.
    """
    # Déjà appelé ? On ne refait pas.
    if ctx.metadata.get("architect_plan"):
        return

    if not _plan_is_complex(plan):
        return

    architect = getattr(orch, "architect", None)
    if architect is None:
        logger.warning(
            "⚠️ [PLANNER_FLOW] Architect unavailable for complex plan"
        )
        return

    meta["timeline"].append(
        _log(
            "PLANNER_ARCHITECT_TRIGGER",
            f"[PlannerFlow] Plan complexe ({len(plan.get('steps', []))} steps) "
            "→ appel ArchitectAgent",
        )
    )

    try:
        arch_plan = await architect.run(ctx)
        if isinstance(arch_plan, dict):
            ctx.metadata["architect_plan"] = arch_plan
            meta["architect_used"] = True  # Phase 5 — instrumentation
            logger.info(
                "🔍 [PLANNER_FLOW] Architect plan generated"
            )
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "💥 [PLANNER_FLOW] ArchitectAgent failed: %s", exc
        )

# ---------------------------------------------------------------------------
# Iteration
# ---------------------------------------------------------------------------

async def _run_iteration(
    orch,
    ctx,
    iteration: int,
    meta: dict[str, Any],
):
    """
    Exécute une itération complète du planner.

    Retourne :
        ("return", result)
        ("retry", None)
    """
    plan, error_meta = await _generate_plan(orch, ctx, iteration, meta)

    if plan is None:
        return (
            "return",
            (
                "[Planner] Invalid plan",
                error_meta or invalid_plan_meta("[Planner] Plan non structuré"),
            ),
        )

    await _maybe_run_architect(orch, ctx, plan, meta)

    prepared_plan, prepare_error = prepare_plan(
        plan,
        user_input=getattr(ctx, "user_input", "") or "",
    )

    if prepare_error is not None:
        return (
            "return",
            (
                "[Planner] Invalid step format",
                prepare_error,
            ),
        )

    if prepared_plan is None:
        return (
            "return",
            (
                "[Planner] Invalid step format",
                invalid_plan_meta("[Planner] Plan non structuré"),
            ),
        )

    # Phase 5 — instrumentation : détecter si le plan contient analysis
    if _plan_has_analysis_step(prepared_plan):
        meta["analysis_used"] = True
        meta["timeline"].append(
            _log(
                "PLANNER_ANALYSIS_DETECTED",
                "[PlannerFlow] Step analysis détecté dans le plan",
            )
        )

    # NOUVEAU : injecter un step review automatique
    prepared_plan = _ensure_review_step(prepared_plan)

    result, meta_exec = await _execute_and_merge(
        orch, ctx, prepared_plan, meta
    )

    status, result = _handle_execution_result(
        result, meta_exec, ctx, meta
    )

    if status == "approved":
        return "return", (result, meta)

    if status in {"rejected", "fix_required"}:
        return "retry", None

    return "return", (result, meta)


# ---------------------------------------------------------------------------
# Max iterations
# ---------------------------------------------------------------------------

def _handle_max_iterations(meta: dict[str, Any]):
    meta["timeline"].append(
        _log(
            "PLANNER_MAX_ITERS",
            "[Planner] Max iterations reached",
        )
    )

    return (
        "[ERROR] Too many correction iterations",
        meta,
    )


# ---------------------------------------------------------------------------
# Main planner flow
# ---------------------------------------------------------------------------

async def handle_planner_flow(
    orch,
    ctx,
) -> tuple[Any, dict[str, Any]]:
    """Exécute le planner flow avec boucle de correction."""
    meta = new_meta()

    for iteration in range(1, MAX_ITERATIONS + 1):
        status, value = await _run_iteration(orch, ctx, iteration, meta)

        if status == "retry":
            continue

        if value is None:
            meta["timeline"].append(
                "[Planner] Aucun résultat retourné par l'itération"
            )
            return ("[Planner] No result returned", meta)

        return value

    return _handle_max_iterations(meta)


__all__ = ["handle_planner_flow"]
