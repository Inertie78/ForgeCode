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

from forgecode.benchmarks.agentic.prompt_sources import (
    BenchPromptSource,
    PromptSource,
)

from forgecode.benchmarks.agentic.roles import (
    run_coder,
    run_debugger,
    run_planner,
    run_reviewer,
    run_tester,
    run_tester_fix,
)
from forgecode.benchmarks.agentic.sandbox import SandboxResult, run_code
from forgecode.benchmarks.agentic.tasks import load_external_tests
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

def _error_message(sandbox: SandboxResult) -> str:
    """Message d'erreur normalisé extrait d'une SandboxResult."""
    return sandbox.error or sandbox.stderr or sandbox.stdout or "unknown"


async def _run_tester_fix_loop(
    llm: LLMProtocol,
    code: str,
    tests: str,
    external_tests: str,
    sandbox: SandboxResult,
    steps: list[WorkflowStep],
    *,
    max_attempts: int,
    sandbox_timeout_s: float,
    system_prompt: str,
) -> tuple[str, SandboxResult]:
    """
    Boucle tester_fix : corrige les TESTS tant que la sandbox échoue.

    Returns:
        (tests_finaux, sandbox_finale)
    """
    for _ in range(max_attempts):
        if sandbox.passed:
            break

        tests = await run_tester_fix(
            llm, code, tests, _error_message(sandbox),
            system_prompt=system_prompt,
        )
        step = WorkflowStep(STEP_TESTER_FIX, code=tests)
        steps.append(step)

        sandbox = await run_code(
            code, tests, external_tests,
            timeout_s=sandbox_timeout_s,
        )
        step.sandbox = sandbox

    return tests, sandbox


async def _run_debugger_loop(
    llm: LLMProtocol,
    code: str,
    tests: str,
    external_tests: str,
    sandbox: SandboxResult,
    steps: list[WorkflowStep],
    *,
    max_attempts: int,
    sandbox_timeout_s: float,
    system_prompt: str,
) -> tuple[str, SandboxResult]:
    """
    Boucle debugger : corrige le CODE tant que la sandbox échoue.

    Returns:
        (code_final, sandbox_finale)
    """
    for _ in range(max_attempts):
        if sandbox.passed:
            break

        code = await run_debugger(
            llm, code, tests, _error_message(sandbox),
            system_prompt=system_prompt,
        )
        step = WorkflowStep(STEP_DEBUGGER, code=code)
        steps.append(step)

        sandbox = await run_code(
            code, tests, external_tests,
            timeout_s=sandbox_timeout_s,
        )
        step.sandbox = sandbox

    return code, sandbox


async def _run_sandbox_with_retries(
    llm: LLMProtocol,
    code: str,
    tests: str,
    external_tests: str,
    *,
    max_tester_fix_attempts: int,
    max_debug_attempts: int,
    sandbox_timeout_s: float,
    steps: list[WorkflowStep],
    tester_fix_prompt: str,
    debugger_prompt: str,
) -> tuple[str, str, SandboxResult]:
    """
    Exécute la sandbox puis les retries (tester_fix → debugger).

    Ordre :
        1. Sandbox initiale (code + tests)
        2. Tester_fix (si tests échouent) : corrige les TESTS
        3. Debugger (si toujours échec) : corrige le CODE

    Returns:
        (code_final, tests_finaux, sandbox_finale)
    """
    sandbox: SandboxResult = await run_code(
        code, tests, external_tests,
        timeout_s=sandbox_timeout_s,
    )

    tests, sandbox = await _run_tester_fix_loop(
        llm, code, tests, external_tests, sandbox, steps,
        max_attempts=max_tester_fix_attempts,
        sandbox_timeout_s=sandbox_timeout_s,
        system_prompt=tester_fix_prompt,
    )

    code, sandbox = await _run_debugger_loop(
        llm, code, tests, external_tests, sandbox, steps,
        max_attempts=max_debug_attempts,
        sandbox_timeout_s=sandbox_timeout_s,
        system_prompt=debugger_prompt,
    )

    return code, tests, sandbox

async def run_workflow(  # pylint: disable=too-many-locals
    llm: LLMProtocol,
    task: dict[str, Any],
    *,
    max_debug_attempts: int = DEFAULT_MAX_DEBUG_ATTEMPTS,
    max_tester_fix_attempts: int = DEFAULT_MAX_TESTER_FIX_ATTEMPTS,
    sandbox_timeout_s: float = DEFAULT_SANDBOX_TIMEOUT_S,
    prompt_source: PromptSource | None = None,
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
    external_tests = load_external_tests(task)
    steps: list[WorkflowStep] = []
    error: Optional[str] = None
    prompts = prompt_source or BenchPromptSource()

    try:
        # --- 1. Planner ---
        task_description = task.get("description", "") or task.get("user_prompt", "")
        initial_code = task.get("initial_code", "") or ""
        plan = await run_planner(
            llm, task_description, initial_code=initial_code,
            system_prompt=prompts.planner(),
        )

        steps.append(WorkflowStep(STEP_PLANNER, code=plan))

        # --- 2. Coder ---
        code = await run_coder(
            llm, plan, initial_code=initial_code,
            system_prompt=prompts.coder(),
        )

        steps.append(WorkflowStep(STEP_CODER, code=code))

        # --- 3. Tester ---
        tests = await run_tester(
            llm, code,
            system_prompt=prompts.tester(),
        )
        steps.append(WorkflowStep(STEP_TESTER, code=tests))

        # --- 4. Sandbox + retries (tester_fix, debugger) ---
        code, tests, sandbox = await _run_sandbox_with_retries(
            llm, code, tests, external_tests,
            max_tester_fix_attempts=max_tester_fix_attempts,
            max_debug_attempts=max_debug_attempts,
            sandbox_timeout_s=sandbox_timeout_s,
            steps=steps,
            tester_fix_prompt=prompts.tester_fix(),
            debugger_prompt=prompts.debugger(),
        )

        # Attache la sandbox au dernier step qui en a une
        # (tester_fix, debugger, ou coder si pas de retry)
        if steps and steps[-1].step_name in ("tester_fix", "debugger"):
            steps[-1].sandbox = sandbox
        else:
            # Pas de retry → la sandbox va sur le coder
            for step in reversed(steps):
                if step.step_name == STEP_CODER:
                    step.sandbox = sandbox
                    break

        # --- 6. Reviewer (reçoit code + tests + statut sandbox) ---
        reviewer_result = await run_reviewer(
            llm, code, tests,
            sandbox.passed,
            external_passed=sandbox.external_passed,
            system_prompt=prompts.reviewer(),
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
