# agents/orchestrator/planner_flow/autonomous_bridge.py

"""Bridge between the orchestrator loop and :class:`AutonomousPlanner`.

When ``OrchestratorConfig.use_autonomous_planner`` is ``True``,
:func:`run_iteration` delegates here instead of running the classic
``generate_plan → prepare_plan → execute_plan`` chain.

This module is **opt-in only**: by default nothing here is touched.
The bridge reimplements its own ``_execute_and_merge`` (3 lines)
rather than factoring the one in :mod:`iteration` — duplicating
three lines is cheaper than risking a regression in the default
path (see journal D11).

Flow:

1. Build an :class:`AutonomousPlanner` from ``orch.llm``.
2. Call ``planner.plan(ctx.user_input, workspace)``.
3. If ``not plan.is_complete`` → escalate (terminal).
4. Execute ``plan`` (converted to the dict shape expected by
   ``prepare_plan`` / ``execute_plan``).
5. On execution failure, call ``planner.revise(plan, failure, n)``
   and retry, up to ``_MAX_REVISIONS`` times.
5bis. On ``approved``, run the :class:`SemanticEvaluator`. If it
   reports ``satisfied=False``, treat its ``reasons`` as the new
   ``failure`` and revise (shared ``_MAX_REVISIONS`` budget). If
   evaluation itself raises (``LLMError`` / ``EvaluationError``),
   escalate — we cannot decide without a verdict.
6. On exhausted budget → escalate (terminal).
"""

from __future__ import annotations

import json

from pathlib import Path
from typing import Any, TypeGuard

from forgecode.core.exceptions import LLMError
from forgecode.core.logger import LoggerManager
from forgecode.core.planning.autonomous_planner import (
    _MAX_REVISIONS,
    AutonomousPlanner,
)
from forgecode.core.planning.evaluation import EvaluationError
from forgecode.core.planning.plan import (
    Plan,
    PlanError,
    plan_to_dict,
)
from forgecode.core.planning.semantic_evaluator import SemanticEvaluator

from ..executor import execute_plan
from ..metadata import merge_meta
from .execution_result import (
    extract_diff,
    handle_execution_result,
)
from .plan_validation import prepare_plan
from .read_injection import inject_reads_before_edits
from .review_injection import ensure_review_step

# Tools that EDIT an existing file. If, after ``target_files``
# filtering, one of these steps has lost all its ``files``, the
# LLM tried to edit an unknown file — a genuine escalation case.
_EDIT_TOOLS: frozenset[str] = frozenset({
    "edit_file",
    "ast_edit",
    "generate_patch_from_instructions",
    "auto_refactor",
})

_ORPHAN_RUN_TESTS_MARKER = "[orphan_run_tests]"

logger = LoggerManager.get_logger(__name__)


# ----------------------------------------------------------------------
# Public entry point
# ----------------------------------------------------------------------


async def run_autonomous_iteration(
    orch: Any,
    ctx: Any,
    iteration: int,
    meta: dict[str, Any],
) -> tuple[str, Any]:
    """Run a full planner iteration with the AutonomousPlanner.

    Drop-in replacement for :func:`iteration.run_iteration` when
    ``orch.config.use_autonomous_planner`` is ``True``.

    Args:
        orch: Orchestrator instance.
        ctx: Agent context (must have ``user_input``).
        iteration: Current iteration number (1-indexed). Used only
            for logging — the revision counter lives in
            ``orch.state.revision_count``.
        meta: Planner metadata (mutated in place).

    Returns:
        ``(status, result)`` with the same semantics as
        :func:`iteration.run_iteration`:
            - ``("return", (result, meta))`` (terminal)
            - ``("retry", None)`` (loop should continue)
    """

    planner = AutonomousPlanner(
        _resolve_planner_llm(orch),
        memory=getattr(orch, "procedural_memory", None),
        recall_k=3,
        allow_unknown_files=getattr(orch.config, "allow_unknown_files", False),
    )

    evaluator = SemanticEvaluator(_resolve_planner_llm(orch)) # D25: one instance
    workspace = Path(orch.config.workspace_root)  # D24: computed once
    objective = getattr(ctx, "user_input", "") or ""

    logger.info(
        "🤖 [AutonomousBridge] iteration=%d, objective=%r",
        iteration,
        objective[:80],
    )

    # ---- Initial plan ------------------------------------------------
    try:
        plan = await planner.plan(objective, workspace)
    except (PlanError, Exception) as exc:  # noqa: BLE001
        # Any planner failure (LLMError, PlanError, prompt missing)
        # is terminal: we cannot execute what we cannot plan.
        return _escalate(
            meta,
            reason="planning_failed",
            detail=str(exc),
            ctx=ctx,
        )

    # D34.1-02 : exposer le plan pour AutonomousLoop (bloc 34).
    meta["plan"] = plan

    if not plan.is_complete:
        reason = _incomplete_reason(plan)
        if reason == "orphan_run_tests":
            # Bug B : plan presque complet → revise (pas d'escalade).
            # On définit failure pour que le for ci-dessous appelle
            # planner.revise() au premier tour.
            failure = plan.rationale or "plan incomplete"
        else:
            return _escalate(
                meta,
                reason=reason,
                detail=plan.rationale,
                ctx=ctx,
            )

    # ---- Revision loop ----------------------------------------------
    failure: str | None = None
    for revision_number in range(1, _MAX_REVISIONS + 1):
        if failure is not None:
            orch.state.record_revision()
            logger.info(
                "🤖 [AutonomousBridge] revision #%d",
                revision_number,
            )
            try:
                plan = await planner.revise(
                    plan, failure, revision_number=revision_number
                )
            except (PlanError, Exception) as exc:  # noqa: BLE001
                return _escalate(
                    meta,
                    reason="revision_failed",
                    detail=str(exc),
                    ctx=ctx,
                )

            # D34.1-02 : mettre à jour le plan après révision.
            meta["plan"] = plan

            if not plan.is_complete:
                return _escalate(
                    meta,
                    reason="revised_plan_incomplete",
                    detail=plan.rationale,
                    ctx=ctx,
                )

        status, result, failure = await _execute_round(
            orch, ctx, plan, meta, evaluator, objective, workspace
        )
        if status == "return":
            orch.state.reset_revisions()
            return "return", (result, meta)

    # Budget exhausted.
    return _escalate(
        meta,
        reason="max_revisions_exceeded",
        detail=failure or "unknown failure",
        ctx=ctx,
    )


# ----------------------------------------------------------------------
# Execution round
# ----------------------------------------------------------------------


async def _execute_round(
    orch: Any,
    ctx: Any,
    plan: Plan,
    meta: dict[str, Any],
    evaluator: SemanticEvaluator,
    objective: str,
    workspace: Path,
) -> tuple[str, Any, str | None]:
    """Convert ``plan`` to dict, execute it, interpret the result.

    Returns:
        ``(status, result, failure)``. ``status`` is ``"return"``
        (terminal) or ``"retry"`` (caller should revise). ``failure``
        is a human-readable message when ``status == "retry"``.
    """
    plan_dict = plan_to_dict(plan)

    prepared, prepare_error = prepare_plan(
        plan_dict,
        user_input=getattr(ctx, "user_input", "") or "",
    )
    if prepare_error is not None or prepared is None:
        # A validated :class:`Plan` should survive prepare_plan;
        # if it does not, the executor cannot do anything with it.
        return (
            "return",
            (
                "[AutonomousPlanner] Invalid prepared plan",
                prepare_error or _invalid_meta(meta),
            ),
            None,
        )

    prepared = inject_reads_before_edits(prepared)
    prepared = ensure_review_step(prepared)

    result, meta_exec = await execute_plan(orch, prepared, ctx)
    merge_meta(meta, meta_exec)

    status, result = handle_execution_result(
        result, meta_exec, ctx, meta
    )
    if status == "approved":
        # D21: gate the terminal "approved" on the semantic verdict.
        verdict, escalation = await _semantic_gate(
            evaluator=evaluator,
            objective=objective,
            meta_exec=meta_exec,
            workspace=workspace,
            ctx=ctx,
            meta=meta,
        )
        if escalation is not None:
            return "return", escalation, None
        if verdict is None:
            # satisfied=True → close as approved (existing behaviour).
            return "return", (result, meta), None
        # satisfied=False → revise with the reasons as failure (D22).
        return "retry", None, verdict

    if status == "review_rejected":
        # Safety rejection is terminal in the classic path; same
        # here — we do not retry after a hard review veto.
        return "return", (result, meta), None

    if status in {"rejected", "fix_required"}:
        failure = (
            f"execution status={status}; "
            f"result={_short(result)}"
        )
        return "retry", None, failure

    return "return", (result, meta), None


# ----------------------------------------------------------------------
# Semantic gate
# ----------------------------------------------------------------------


async def _semantic_gate(
    *,
    evaluator: SemanticEvaluator,
    objective: str,
    meta_exec: dict[str, Any],
    workspace: Path,
    ctx: Any,
    meta: dict[str, Any],
) -> tuple[str | None, Any | None]:
    """Run the semantic evaluator on an ``approved`` execution.

    D34.4-02 : si ``write_file`` a réussi (``last_result["success"]
    == True`` avec un ``path``), on considère satisfait **sans**
    appeler l'évaluateur. ``write_file`` ne produit pas de diff
    (contrairement à ``edit_file``) — le diff vide est normal et
    l'évaluateur le rejetterait à tort.

    D34.4-05 : dans ce cas, on pose une ``EvaluationResult``
    synthétique dans ``meta["evaluation"]`` pour qu'``AutonomousLoop``
    s'arrête (il attend ``meta["evaluation"].satisfied == True``).

    Returns:
        ``(failure, escalation)``:

        - ``(None, None)``: verdict ``satisfied=True`` → caller closes.
        - ``(reasons, None)``: verdict ``satisfied=False`` → caller
          revises with ``reasons`` as failure.
        - ``(None, (message, meta))``: evaluation itself failed →
          caller returns terminal escalation.
    """
    diff = extract_diff(meta_exec)

    # D34.4-02/04/05 : write_file réussi = satisfait (pas de diff).
    last_result = _extract_last_result(meta_exec, ctx, meta)
    if _is_write_file_success(last_result):
        written_path = last_result.get("path", "?")
        logger.info(
            "🤖 [AutonomousBridge] semantic gate: satisfied via "
            "write_file success (path=%s)",
            written_path,
        )
        # D34.4-05 : poser une évaluation synthétique pour
        # AutonomousLoop (qui attend meta["evaluation"].satisfied
        # pour s'arrêter). Sans ça, AutonomousLoop reboucle 8 fois.
        from forgecode.core.planning.evaluation import EvaluationResult
        meta["evaluation"] = EvaluationResult(
            satisfied=True,
            reasons=(
                f"write_file succeeded: {written_path}",
            ),
            confidence=1.0,
            examples_run=(),
        )
        return None, None

    try:
        verdict = await evaluator.evaluate(
            objective=objective,
            diff=diff,
            tests_passed=True,  # reached only after handle_execution_result approved
            workspace=workspace,
        )
    except (LLMError, EvaluationError) as exc:
        logger.warning(
            "🤖 [AutonomousBridge] semantic evaluation failed: %s",
            exc,
        )
        escalation = _escalate(
            meta,
            reason="evaluation_failed",
            detail=str(exc),
            ctx=ctx,
        )
        return None, escalation

    # D34.1-02 : exposer le verdict pour AutonomousLoop (bloc 34).
    meta["evaluation"] = verdict

    if verdict.satisfied:
        logger.info(
            "🤖 [AutonomousBridge] semantic gate: satisfied "
            "(confidence=%.2f, %d example(s))",
            verdict.confidence,
            len(verdict.examples_run),
        )
        return None, None

    reasons = "; ".join(verdict.reasons) or "no reason provided"
    logger.info(
        "🤖 [AutonomousBridge] semantic gate: NOT satisfied — %s",
        reasons,
    )
    return f"semantic evaluation rejected the plan: {reasons}", None


def _extract_last_result(
    meta_exec: dict[str, Any], ctx: Any, meta: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Extrait le dernier résultat d'exécution (write_file / handler).

    D34.4-04 : cherche dans ``meta_exec["last_edit_result"]`` (posé
    par ``dispatch_edit``) puis ``meta_exec["last_handler_result"]``
    (posé par ``dispatch_handler``), puis ``meta`` (si différent).
    """
    # 1. meta_exec (le dict que dispatch_edit a muté)
    for source in (meta_exec, meta):
        if source is None:
            continue
        for key in ("last_edit_result", "last_handler_result"):
            raw = source.get(key)
            if raw is not None:
                parsed = _coerce_json_result(raw)
                if parsed is not None:
                    return parsed

    # 2. Fallback : ctx.last_result
    raw = getattr(ctx, "last_result", None)
    return _coerce_json_result(raw)

def _coerce_json_result(raw: Any) -> dict[str, Any] | None:
    """Normalise un résultat (dict ou string JSON) en dict."""
    if raw is None:
        return None
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return None
        return parsed if isinstance(parsed, dict) else None
    if isinstance(raw, dict):
        return raw
    return None

def _is_write_file_success(
    last_result: dict[str, Any] | None,
) -> TypeGuard[dict[str, Any]]:
    """``True`` si ``last_result`` est un ``write_file`` réussi.

    D34.4-02 : ``write_file`` ne produit pas de diff, mais
    ``last_result["success"] == True`` avec un ``path`` valide
    prouve que le fichier a été écrit.

    D34.4-03 : ``TypeGuard`` permet à Pylance de savoir que
    ``last_result`` est ``dict[str, Any]`` (non-None) dans le bloc
    ``if _is_write_file_success(last_result):``, ce qui évite
    l'erreur « get n'est pas un attribut connu de None ».
    """
    if not isinstance(last_result, dict):
        return False
    if last_result.get("success") is not True:
        return False
    path = last_result.get("path")
    return isinstance(path, str) and bool(path)


def _incomplete_reason(plan: Plan) -> str:
    """Retourne la raison d'escalade d'un plan incomplet (bug #3).

    Distinction introduite par le fix bug #3 :

    - ``edit_unknown_file`` : le plan contient au moins un step
      d'édition (``edit_file``, ``ast_edit``, …) qui a perdu tous
      ses ``files`` après filtrage par ``target_files``. C'est un
      cas d'escalade **précis** : l'agent veut éditer un fichier
      qu'il ne connaît pas.
    - ``initial_plan_incomplete`` : tout autre cas (plan vide,
      is_complete=False posé par le LLM, rationale manquant, …).
      Message historique conservé pour compat.
    """
    if plan.rationale and _ORPHAN_RUN_TESTS_MARKER in plan.rationale:
        logger.warning(
            "🚨 [AutonomousBridge] orphan_run_tests: plan downgraded "
            "by plan_targeting (run_tests references an uncreated file)"
        )
        return "orphan_run_tests"

    for step in plan.steps:
        if step.tool in _EDIT_TOOLS and not step.files:
            logger.warning(
                "🚨 [AutonomousBridge] edit_unknown_file: step %s "
                "(tool=%s) has no known file",
                step.id,
                step.tool,
            )
            return "edit_unknown_file"
    return "initial_plan_incomplete"

# ----------------------------------------------------------------------
# Escalation helpers
# ----------------------------------------------------------------------

def _escalate(
    meta: dict[str, Any],
    *,
    reason: str,
    detail: str,
    ctx: Any,
) -> tuple[str, Any]:
    """Mark ``meta`` as an escalation and return a terminal tuple."""
    meta["escalation"] = {
        "reason": reason,
        "detail": detail,
        "objective": getattr(ctx, "user_input", ""),
    }
    logger.warning(
        "🚨 [AutonomousBridge] escalation: %s — %s",
        reason,
        detail[:200],
    )
    message = (
        f"[AutonomousPlanner] Escalated to human: {reason}. "
        f"Reason: {detail[:500]}"
    )
    return "return", (message, meta)


def _invalid_meta(meta: dict[str, Any]) -> dict[str, Any]:
    meta["error"] = "invalid_prepared_plan"
    return meta


def _short(value: Any, max_chars: int = 300) -> str:
    s = repr(value)
    return s if len(s) <= max_chars else f"{s[:max_chars]}…"


def _resolve_planner_llm(orch: Any) -> Any:
    """Résout le LLM pour le planner (D34.3-05).

    Priorité :
    1. ``orch.config.llm`` (explicite).
    2. ``orch.config.model_manager`` → LazyLLM pour le rôle ``coding``.
    3. ``orch.llm`` (legacy).

    Raises:
        ValueError: si aucun LLM ne peut être résolu.
    """
    config = getattr(orch, "config", None)
    llm = getattr(config, "llm", None) if config is not None else None
    if llm is not None:
        return llm

    model_manager = (
        getattr(config, "model_manager", None) if config is not None else None
    )

    if model_manager is not None:
        from forgecode.models.core.lazy_llm import LazyLLM

        try:
            role_config = model_manager.get_config_for_role("planner")
            return LazyLLM(
                role="planner",
                manager=model_manager,
                config=role_config,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "could not resolve LazyLLM for role 'planner': %s", exc
            )

    legacy = getattr(orch, "llm", None)
    if legacy is not None:
        return legacy

    raise ValueError(
        "autonomous_bridge cannot resolve LLM: "
        "config.llm, config.model_manager, and orch.llm are all unavailable"
    )
