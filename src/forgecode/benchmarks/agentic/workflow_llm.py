# benchmarks/agentic/workflow_llm.py

"""
Workflow agentique en mode LLM direct.

Enchaîne les rôles (planner → coder → tester → debugger → reviewer)
en appelant le LLM directement, sans passer par l'AgentOrchestrator.

Responsabilités :
    - orchestrer les 5 rôles dans le bon ordre
    - appeler la sandbox pour valider code + tests
    - boucler sur le debugger (max N tentatives, early stop)
    - appeler le reviewer en fin de workflow
    - déléguer le scoring à scorer.score_workflow

Ne fait pas :
    - le scoring détaillé (voir scorer.py)
    - l'exécution sandbox (voir sandbox.py)
    - les prompts par rôle (voir roles.py)

Design :
    - WorkflowResult = score + steps + error (auditable, sérialisable)
    - max_debug_attempts configurable (défaut 3)
    - early stop dès que la sandbox passe
    - reviewer systématique (permet la matrice de confusion)
    - aucune exception ne sort : capturée dans WorkflowResult.error
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from forgecode.benchmarks.agentic.protocols import LLMProtocol

from forgecode.benchmarks.agentic.roles import (
    run_coder,
    run_debugger,
    run_planner,
    run_reviewer,
    run_tester,
    run_tester_fix,
)
from forgecode.benchmarks.agentic.sandbox import SandboxResult, run_code
from forgecode.benchmarks.agentic.scorer import (
    STEP_CODER,
    STEP_DEBUGGER,
    WorkflowScore,
    WorkflowStep,
    score_workflow,
)


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_MAX_DEBUG_ATTEMPTS = 3
DEFAULT_SANDBOX_TIMEOUT_S = 10.0

DEFAULT_MAX_TESTER_FIX_ATTEMPTS = 1
STEP_TESTER_FIX = "tester_fix"

STEP_PLANNER = "planner"
STEP_TESTER = "tester"
STEP_REVIEWER = "reviewer"

# ---------------------------------------------------------------------------
# RÉSULTAT
# ---------------------------------------------------------------------------


@dataclass
class WorkflowResult:
    """
    Résultat complet d'un workflow (auditable, sérialisable).

    Contient à la fois les métriques (score) et les preuves (steps),
    plus une éventuelle erreur technique hors-sandbox.
    """

    task_id: str
    score: WorkflowScore
    steps: list[WorkflowStep] = field(default_factory=list)
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "score": self.score.to_dict(),
            "steps": [s.to_dict() for s in self.steps],
            "error": self.error,
        }


# ---------------------------------------------------------------------------
# WORKFLOW
# ---------------------------------------------------------------------------


async def run_workflow(
    llm: LLMProtocol,
    task: dict[str, Any],
    *,
    max_debug_attempts: int = DEFAULT_MAX_DEBUG_ATTEMPTS,
    max_tester_fix_attempts: int = DEFAULT_MAX_TESTER_FIX_ATTEMPTS,
    sandbox_timeout_s: float = DEFAULT_SANDBOX_TIMEOUT_S,
) -> WorkflowResult:
    """
    Exécute un workflow agentique complet (mode LLM direct).

    Ordre : planner → coder → tester → sandbox → (debugger → sandbox)* →
            reviewer → score

    Args:
        llm                : backend LLM
        task               : spécification (issue de tasks/*.json)
        max_debug_attempts : nombre max d'itérations debugger (early stop)
        sandbox_timeout_s  : timeout par exécution sandbox

    Returns:
        WorkflowResult (jamais d'exception levée).
    """
    task_id = task.get("id", "unknown")
    steps: list[WorkflowStep] = []
    error: Optional[str] = None

    try:
        # --- 1. Planner ---
        task_description = task.get("description", "") or task.get("user_prompt", "")
        initial_code = task.get("initial_code", "") or ""
        plan = await run_planner(
            llm, task_description, initial_code=initial_code
        )
        steps.append(WorkflowStep(STEP_PLANNER, code=plan))

        # --- 2. Coder ---
        code = await run_coder(llm, plan, initial_code=initial_code)
        steps.append(WorkflowStep(STEP_CODER, code=code))

        # --- 3. Tester ---
        tests = await run_tester(llm, code)
        steps.append(WorkflowStep(STEP_TESTER, code=tests))

# --- 4. Sandbox initial ---
        sandbox: SandboxResult = await run_code(
            code, tests, timeout_s=sandbox_timeout_s
        )
        steps[-2].sandbox = sandbox  # steps[-2] = coder

        # --- 4b. Tester_fix si les tests échouent (1 seule fois) ---
        # On suppose que le code peut être bon et les tests mauvais.
        for _ in range(max_tester_fix_attempts):
            if sandbox.passed:
                break
            error_msg = (
                sandbox.error
                or sandbox.stderr
                or sandbox.stdout
                or "unknown"
            )
            tests = await run_tester_fix(llm, code, tests, error_msg)
            step = WorkflowStep(STEP_TESTER_FIX, code=tests)
            steps.append(step)
            sandbox = await run_code(
                code, tests, timeout_s=sandbox_timeout_s
            )
            step.sandbox = sandbox

        # --- 5. Boucle debugger (early stop) ---
        # Le debugger reçoit code + tests + erreur, mais ne peut modifier
        # QUE le code (les tests restent figés, cf. roles.run_debugger).
        for _ in range(max_debug_attempts):
            if sandbox.passed:
                break
            error_msg = (
                sandbox.error
                or sandbox.stderr
                or sandbox.stdout
                or "unknown"
            )
            code = await run_debugger(llm, code, tests, error_msg)
            step = WorkflowStep(STEP_DEBUGGER, code=code)
            steps.append(step)
            sandbox = await run_code(
                code, tests, timeout_s=sandbox_timeout_s
            )
            step.sandbox = sandbox

        # --- 6. Reviewer (reçoit code + tests + statut sandbox) ---
        reviewer_result = await run_reviewer(
            llm, code, tests, sandbox.passed
        )
        steps.append(
            WorkflowStep(STEP_REVIEWER, code=str(reviewer_result))
        )

        # --- 7. Score ---
        task_for_score = dict(task)
        task_for_score["_generated_tests"] = tests
        task_for_score["_reviewer_verdict"] = reviewer_result.get("verdict")
        score = score_workflow(steps, task_for_score)

    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"
        score = score_workflow(steps, task)

    return WorkflowResult(
        task_id=task_id,
        score=score,
        steps=steps,
        error=error,
    )


def run_workflow_sync(
    llm: LLMProtocol,
    task: dict[str, Any],
    **kwargs: Any,
) -> WorkflowResult:
    """Wrapper synchrone (usage depuis script)."""
    import asyncio

    return asyncio.run(run_workflow(llm, task, **kwargs))


__all__ = [
    "WorkflowResult",
    "run_workflow",
    "run_workflow_sync",
    "DEFAULT_MAX_DEBUG_ATTEMPTS",
    "DEFAULT_SANDBOX_TIMEOUT_S",
    "DEFAULT_MAX_TESTER_FIX_ATTEMPTS",
    "STEP_PLANNER",
    "STEP_TESTER",
    "STEP_TESTER_FIX",
    "STEP_REVIEWER",
]
