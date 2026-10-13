# benchmarks/agentic/workflow_orch/runner.py

"""Point d'entrée : run_workflow_orch."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.agentic.power_monitor import measure_power
from forgecode.benchmarks.agentic.sandbox import run_code
from forgecode.benchmarks.agentic.scorer import (
    WorkflowScore,
    WorkflowStep,
    score_workflow,
)
from forgecode.benchmarks.agentic.tasks import load_external_tests
from forgecode.benchmarks.agentic.workflow_llm import (
    STEP_TESTER,
    WorkflowResult,
)
from forgecode.core.logger import LoggerManager

from .audit import OrchRunContext
from .constants import DEFAULT_SANDBOX_TIMEOUT_S, STEP_ORCH
from .extraction import _ExtractionResult, _extract_solution
from .generator import _build_default_tests
from .quality_measure import (
    build_quality_metrics,
    list_quality_files,
    measure_quality,
)
from .workspace import (
    _cleanup_new_files,
    _snapshot_files,
    _write_initial_files,
)


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS DE run_workflow_orch
# ---------------------------------------------------------------------------


def _prepare_workspace(
    orchestrator: Any,
    task: dict[str, Any],
    workspace: Optional[Path],
) -> tuple[Path, set[Path]]:
    """
    Prépare le workspace : résolution, snapshot, écriture initiale,
    suppression de solution.py résiduel.

    Returns:
        (workspace, files_before)
    """
    if workspace is None:
        workspace = Path(orchestrator.config.workspace_root)

    files_before = _snapshot_files(workspace)

    solution_path = workspace / "solution.py"
    if solution_path.exists():
        solution_path.unlink()

    _write_initial_files(workspace, task)
    return workspace, files_before


def _extract_agents_meta(meta: dict[str, Any]) -> dict[str, Any]:
    """Construit le dict d'instrumentation agents depuis le meta."""
    return {
        "architect_used": bool(meta.get("architect_used", False)),
        "analysis_used": bool(meta.get("analysis_used", False)),
        "debugger_used": meta.get("debug_result") is not None,
        "reviewer_used": meta.get("review_result") is not None,
        "timeline": list(meta.get("timeline", [])),
    }


async def _run_orchestrator(
    orchestrator: Any,
    prompt: str,
) -> tuple[Any, dict[str, Any], float]:
    """
    Lance l'orchestrateur et mesure le temps.

    Returns:
        (result, meta, elapsed_s)

    Raises:
        Exception : propagée telle quelle (capturée par l'appelant).
    """
    ctx = orchestrator.context_factory.create(prompt)
    start = time.perf_counter()
    result, meta = await orchestrator.handle_with_meta(ctx)
    elapsed = time.perf_counter() - start
    return result, meta, elapsed


def _prepare_code_and_tests(
    workspace: Path,
    task: dict[str, Any],
    task_id: str,
    steps: list[WorkflowStep],
) -> tuple[Optional[str], Optional[_ExtractionResult], Optional[str]]:
    """
    Extrait le code et construit l'étape tester.

    Returns:
        (error, extraction, tests) — error != None si échec.
    """
    extraction = _extract_solution(workspace, task, task_id)

    if extraction.error:
        steps.append(WorkflowStep("no_code", code=""))
        return extraction.error, extraction, None

    if extraction.code_step is None:
        return (
            "Internal error: extraction returned no code_step",
            extraction,
            None,
        )

    steps.append(extraction.code_step)
    tests = _build_default_tests(task, extraction.code)
    steps.append(WorkflowStep(STEP_TESTER, code=tests))
    return None, extraction, tests


async def _run_sandbox(
    extraction: _ExtractionResult,
    tests: str,
    task: dict[str, Any],
    timeout_s: float,
) -> None:
    """
    Exécute la sandbox (LLM + externes), attache le résultat à
    `extraction.code_step.sandbox`, et log si les tests externes échouent.
    """
    external_tests = load_external_tests(task)
    sandbox = await run_code(
        extraction.code,
        tests,
        external_tests,
        timeout_s=timeout_s,
        extra_files=extraction.extra_files,
    )
    if extraction.code_step is not None:
        extraction.code_step.sandbox = sandbox

    if sandbox.external_passed is False:
        logger.warning(
            "🔴 [BENCH] external_tests ON ÉCHOUÉ :\n"
            "  external_error = %s\n"
            "  external_output (tronqué 2000 chars) :\n%s",
            sandbox.external_error,
            (sandbox.external_output or "")[:2000],
        )


def _score_and_finalize(
    steps: list[WorkflowStep],
    task: dict[str, Any],
    tests: str,
    meta_agents: dict[str, Any],
    quality_dict: Optional[dict[str, Any]] = None,
) -> WorkflowScore:
    """
    Score le workflow avec les métadonnées nécessaires.

    #31-bis : injecte `_quality_metrics` si fourni, pour activer
    la dimension QUALITY (25% opt-in).
    """
    task_for_score = dict(task)
    task_for_score["_generated_tests"] = tests
    task_for_score["_reviewer_verdict"] = None
    task_for_score["_meta_agents"] = meta_agents
    if quality_dict is not None:
        task_for_score["_quality_metrics"] = quality_dict
    return score_workflow(steps, task_for_score)


# ---------------------------------------------------------------------------
# POINT D'ENTRÉE
# ---------------------------------------------------------------------------


async def run_workflow_orch(  # pylint: disable=too-many-locals
    orchestrator: Any,
    task: dict[str, Any],
    *,
    sandbox_timeout_s: float = DEFAULT_SANDBOX_TIMEOUT_S,
    workspace: Optional[Path] = None,
) -> WorkflowResult:
    """
    Exécute un workflow agentique via AgentOrchestrator.

    L'orchestrateur écrit dans `orchestrator.config.workspace_root`
    (configuré à la création). On lit le fichier produit, puis on
    le supprime pour ne pas polluer le run suivant.

    Snapshot AVANT : on capture les fichiers présents à la racine.
    Cleanup APRÈS : on supprime uniquement les fichiers créés.
    """
    task_id = task.get("id", "unknown")
    steps: list[WorkflowStep] = []
    error: Optional[str] = None
    score = WorkflowScore()

    workspace, files_before = _prepare_workspace(orchestrator, task, workspace)

    # #31-bis — mesure qualité AVANT
    tools = getattr(orchestrator, "tools", None)
    quality_files = list_quality_files(task)
    quality_before = await measure_quality(tools, workspace, quality_files)

    with measure_power() as power_total:
        try:
            prompt = task.get("description", "") or task.get("user_prompt", "")

            try:
                result, meta, elapsed = await _run_orchestrator(
                    orchestrator, prompt
                )
            except Exception as exc:  # noqa: BLE001
                error = f"{type(exc).__name__}: {exc}"
                return WorkflowResult(
                    task_id=task_id, score=score, steps=steps, error=error,
                )

            meta_agents = _extract_agents_meta(meta)
            logger.info(
                "🧪 [BENCH] task=%s agents_used=%s",
                task_id,
                {k: v for k, v in meta_agents.items() if k != "timeline"},
            )
            steps.append(WorkflowStep(STEP_ORCH, code=str(result)[:500]))

            error, extraction, tests = _prepare_code_and_tests(
                workspace, task, task_id, steps,
            )
            if error or extraction is None:
                # #31-bis — mesure qualité APRÈS (chemin d'erreur)
                quality_after = await measure_quality(
                    tools, workspace, quality_files,
                )
                quality_dict = build_quality_metrics(
                    quality_before, quality_after,
                )
                task_with_q = dict(task)
                if quality_dict is not None:
                    task_with_q["_quality_metrics"] = quality_dict
                score = score_workflow(steps, task_with_q)
                return WorkflowResult(
                    task_id=task_id, score=score, steps=steps, error=error,
                )

            await _run_sandbox(
                extraction, tests or "", task, sandbox_timeout_s,
            )

            # #31-bis — mesure qualité APRÈS (chemin normal)
            quality_after = await measure_quality(
                tools, workspace, quality_files,
            )
            quality_dict = build_quality_metrics(
                quality_before, quality_after,
            )

            score = _score_and_finalize(
                steps, task, tests or "", meta_agents,
                quality_dict=quality_dict,
            )

            run_ctx = OrchRunContext(
                workspace=workspace,
                prompt=prompt,
                result=result,
                meta=meta,
                elapsed_s=elapsed,
            )
            logger.debug("🧪 [BENCH] run_ctx=%s", run_ctx.to_dict())

        finally:
            _cleanup_new_files(workspace, files_before)

    score.total_power_wh = power_total.total_wh
    score.power_details = power_total.to_dict()

    return WorkflowResult(
        task_id=task_id, score=score, steps=steps, error=error,
    )


def run_workflow_orch_sync(
    orchestrator: Any,
    task: dict[str, Any],
    **kwargs: Any,
) -> WorkflowResult:
    """Wrapper synchrone."""
    import asyncio

    return asyncio.run(run_workflow_orch(orchestrator, task, **kwargs))
