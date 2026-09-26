# benchmarks/agentic/workflow_orch.py

"""
Workflow agentique via AgentOrchestrator (mode prod).

Contrairement à workflow_llm.py qui appelle les LLMs directement avec
des prompts simplifiés, ce module teste le **système ForgeCode complet** :
    - AgentOrchestrator + ses agents de prod
    - prompts de prod (prompts/autonomous/*.md)
    - config models.json (1 LLM par rôle)
    - écriture dans workspace/

Responsabilités :
    - instancier un AgentOrchestrator prêt à l'emploi
    - préparer un workspace temporaire par tâche
    - lancer handle_with_meta(ctx) avec le prompt /auto
    - récupérer le code produit depuis le workspace
    - exécuter ce code via sandbox.py
    - scorer avec scorer.py

Ne fait pas :
    - appeler les LLMs directement (c'est workflow_llm.py)
    - scorer (voir scorer.py)
    - lancer la sandbox (voir sandbox.py)

Design :
    - WorkflowResult compatible avec workflow_llm
    - orchestrateur injecté (testable)
    - workspace temporaire par tâche (pas de pollution)
    - extraction du code : chercher expected.function_name dans les .py
"""

from __future__ import annotations


from models.core.bootstrap import load_models_from_config
from agents.orchestrator.base import AgentOrchestrator
from agents.orchestrator.config import OrchestratorConfig

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from benchmarks.agentic.scorer import (
    WorkflowScore,
    WorkflowStep,
    score_workflow,
)

from benchmarks.agentic.sandbox import SandboxResult, run_code
from benchmarks.agentic.workflow_llm import (
    STEP_TESTER,
    WorkflowResult,
)


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_MODELS_CONFIG = Path("config/models.json")
DEFAULT_SANDBOX_TIMEOUT_S = 30.0   # plus long : l'orchestrateur est plus lent

STEP_ORCH = "orchestrator"


# ---------------------------------------------------------------------------
# BOOTSTRAP
# ---------------------------------------------------------------------------


def build_orchestrator(
    models_config_path: Path = DEFAULT_MODELS_CONFIG,
    workspace_root: Optional[Path] = None,
) -> Any:
    """
    Construit un AgentOrchestrator prêt à l'emploi.

    Args:
        models_config_path : chemin de config/models.json
        workspace_root     : racine du workspace (None → "workspace")

    Returns:
        AgentOrchestrator configuré.

    Raises:
        RuntimeError : si aucun modèle courant n'est configuré.
    """

    manager = load_models_from_config(str(models_config_path))

    current_name = manager.get_current()
    if not current_name:
        raise RuntimeError(
            f"No current model configured in {models_config_path}. "
            "Check the config file."
        )

    current_llm = manager.get(current_name)
    if current_llm is None:
        raise RuntimeError(
            f"Current model '{current_name}' could not be loaded "
            f"from {models_config_path}."
        )

    config = OrchestratorConfig(
        llm=current_llm,
        model_manager=manager,
        workspace_root=str(workspace_root) if workspace_root else "workspace",
    )
    return AgentOrchestrator(config=config)


# ---------------------------------------------------------------------------
# EXTRACTION DU CODE
# ---------------------------------------------------------------------------


def _find_solution_in_workspace(
    workspace: Path,
    function_name: str = "",
    class_name: str = "",
) -> str:
    """
    Cherche le code produit par l'orchestrateur dans le workspace.

    Heuristique :
        1. Si function_name ou class_name fourni → chercher un .py
           qui contient cette définition
        2. Sinon → prendre le .py le plus récent (modifié après
           l'orchestrateur)

    Returns:
        Le contenu du fichier trouvé, ou "" si rien trouvé.
    """
    if not workspace.exists():
        return ""

    py_files = list(workspace.rglob("*.py"))
    if not py_files:
        return ""

    # 1. Chercher par nom de fonction/classe
    if function_name or class_name:
        for py_file in py_files:
            try:
                content = py_file.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue

            if function_name and f"def {function_name}" in content:
                return content
            if class_name and f"class {class_name}" in content:
                return content

    # 2. Fallback : prendre le plus récent
    py_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    try:
        return py_files[0].read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


# ---------------------------------------------------------------------------
# WORKFLOW
# ---------------------------------------------------------------------------


@dataclass
class OrchRunContext:
    """Contexte d'un run orchestrateur (utilisé pour audit)."""

    workspace: Path
    prompt: str
    result: Any = None
    meta: dict[str, Any] = field(default_factory=dict)
    elapsed_s: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "workspace": str(self.workspace),
            "prompt": self.prompt,
            "elapsed_s": round(self.elapsed_s, 3),
            "meta": {
                k: v for k, v in self.meta.items()
                if k in ("timeline", "errors_detected", "retry_count")
            },
        }


async def run_workflow_orch(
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

    Args:
        orchestrator      : AgentOrchestrator prêt
        task              : spécification (tasks/*.json)
        sandbox_timeout_s : timeout sandbox
        workspace         : racine du workspace (défaut : celui de
                            l'orchestrateur)

    Returns:
        WorkflowResult
    """
    import time

    task_id = task.get("id", "unknown")
    steps: list[WorkflowStep] = []
    error: Optional[str] = None
    score = WorkflowScore()

    # Workspace de l'orchestrateur
    if workspace is None:
        workspace = Path(orchestrator.config.workspace_root)

    # Nettoyer solution.py avant (au cas où)
    solution_path = workspace / "solution.py"
    if solution_path.exists():
        solution_path.unlink()

    try:
        # --- 1. Écrire initial_code si présent ---
        initial_code = task.get("initial_code", "") or ""
        if initial_code:
            solution_path.write_text(initial_code, encoding="utf-8")

        # --- 2. Prompt ---
        description = task.get("description", "") or task.get("user_prompt", "")
        prompt = description

        # --- 3. Lancer l'orchestrateur ---
        try:
            ctx = orchestrator.context_factory.create(prompt)

            start = time.perf_counter()
            result, meta = await orchestrator.handle_with_meta(ctx)
            elapsed = time.perf_counter() - start
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"
            return WorkflowResult(
                task_id=task_id,
                score=score,
                steps=steps,
                error=error,
            )

        # --- 4. Enregistrer l'étape orchestrateur ---
        orch_step = WorkflowStep(STEP_ORCH, code=str(result)[:500])
        steps.append(orch_step)

        # --- 5. Extraire le code produit (depuis le workspace de l'orchestrateur) ---
        expected = task.get("expected", {}) or {}
        function_name = expected.get("function_name", "")
        class_name = expected.get("class_name", "")

        code = _find_solution_in_workspace(
            workspace,
            function_name=function_name,
            class_name=class_name,
        )

        if not code:
            error = "Aucun code produit par l'orchestrateur"
            steps.append(WorkflowStep("no_code", code=""))
            score = score_workflow(steps, task)
            return WorkflowResult(
                task_id=task_id,
                score=score,
                steps=steps,
                error=error,
            )

        code_step = WorkflowStep("coder", code=code)
        steps.append(code_step)

        # --- 6. Tests par défaut ---
        tests = _build_default_tests(task, code)
        tests_step = WorkflowStep(STEP_TESTER, code=tests)
        steps.append(tests_step)

        # --- 7. Sandbox ---
        sandbox: SandboxResult = await run_code(
            code, tests, timeout_s=sandbox_timeout_s
        )
        code_step.sandbox = sandbox

        # --- 8. Scorer ---
        task_for_score = dict(task)
        task_for_score["_generated_tests"] = tests
        task_for_score["_reviewer_verdict"] = None
        score = score_workflow(steps, task_for_score)

    finally:
        # Nettoyer le workspace
        if solution_path.exists():
            try:
                solution_path.unlink()
            except OSError:
                pass

    return WorkflowResult(
        task_id=task_id,
        score=score,
        steps=steps,
        error=error,
    )


# ---------------------------------------------------------------------------
# TESTS PAR DÉFAUT
# ---------------------------------------------------------------------------


def _build_default_tests(task: dict[str, Any], code: str) -> str:
    """
    Génère des tests pytest basiques à partir de expected.

    L'orchestrateur ne produit pas de tests séparés. On teste donc
    juste que la fonction/classe existe et est importable.
    """
    expected = task.get("expected", {}) or {}
    function_name = expected.get("function_name", "")
    class_name = expected.get("class_name", "")

    lines = ["from solution import *"]
    if function_name:
        lines.append(f"def test_{function_name}_exists():")
        lines.append(f"    assert callable({function_name})")
    if class_name:
        lines.append(f"def test_{class_name}_exists():")
        lines.append(f"    assert {class_name} is not None")
    if not function_name and not class_name:
        lines.append("def test_imports():")
        lines.append("    pass")
    return "\n".join(lines)


def run_workflow_orch_sync(
    orchestrator: Any,
    task: dict[str, Any],
    **kwargs: Any,
) -> WorkflowResult:
    """Wrapper synchrone."""
    import asyncio

    return asyncio.run(run_workflow_orch(orchestrator, task, **kwargs))


__all__ = [
    "OrchRunContext",
    "build_orchestrator",
    "run_workflow_orch",
    "run_workflow_orch_sync",
    "DEFAULT_MODELS_CONFIG",
    "DEFAULT_SANDBOX_TIMEOUT_S",
    "STEP_ORCH",
]
