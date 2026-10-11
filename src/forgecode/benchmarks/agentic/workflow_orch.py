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
    - extraction du code : cascade stricte (voir find_solution_in_workspace)
    - nettoyage par snapshot : seuls les fichiers créés sont supprimés
    - tests externes (vérité terrain) : chargés depuis tasks/external_tests/
"""

from __future__ import annotations

import os

from forgecode.models.core.bootstrap import load_models_from_config
from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.orchestrator.config import OrchestratorConfig

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.agentic.scorer import (
    WorkflowScore,
    WorkflowStep,
    score_workflow,
)

from forgecode.benchmarks.agentic.sandbox import SandboxResult, run_code
from forgecode.benchmarks.agentic.workflow_llm import (
    STEP_TESTER,
    WorkflowResult,
)

from forgecode.benchmarks.agentic.tasks import load_external_tests
from forgecode.benchmarks.agentic.power_monitor import measure_power
from forgecode.core.logger import LoggerManager


# Désactive l'injection automatique du reviewer en mode benchmark.
# Le reviewer est un mécanisme de sécurité pour le chat/autonome,
# mais il ralentit le benchmark (appel LLM supplémentaire).
#
# Override Phase 5 :
#   FORGECODE_BENCH_WITH_REVIEW=1 forge benchmark --mode orch
# → active le reviewer pour tester son déclenchement.
if os.environ.get("FORGECODE_BENCH_WITH_REVIEW") != "1":
    os.environ.setdefault("FORGECODE_DISABLE_AUTO_REVIEW", "1")


logger = LoggerManager.get_logger(__name__)

# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_MODELS_CONFIG = Path("config/models.json")
DEFAULT_SANDBOX_TIMEOUT_S = 30.0   # plus long : l'orchestrateur est plus lent

STEP_ORCH = "orchestrator"

# Répertoire des tâches (pour localiser external_tests/)
TASKS_DIR = Path(__file__).parent / "tasks"


# ---------------------------------------------------------------------------
# BOOTSTRAP
# ---------------------------------------------------------------------------


def build_orchestrator(
    models_config_path: Path = DEFAULT_MODELS_CONFIG,
    workspace_root: Optional[Path] = None,
) -> Any:
    """
    Construit un AgentOrchestrator prêt à l'emploi.

    IMPORTANT : ne charge AUCUN LLM eager. Le `llm=` n'est
    volontairement PAS passé au config, pour que l'orchestrateur
    utilise des LazyLLM (chargement à la demande) et évite les
    segfaults liés aux évictions mono-instance.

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

    config = OrchestratorConfig(
        llm=None,   # ← NE PAS charger eager : LazyLLM le fera
        model_manager=manager,
        workspace_root=str(workspace_root) if workspace_root else "workspace",
    )
    return AgentOrchestrator(config=config)


# ---------------------------------------------------------------------------
# EXTRACTION DU CODE — MONO-FICHIER
# ---------------------------------------------------------------------------


def find_solution_in_workspace(
    workspace: Path,
    function_name: str = "",
    class_name: str = "",
    task_id: str = "",
) -> str:
    """
    Cherche le code produit par l'orchestrateur dans le workspace.

    Cascade stricte (pas de fallback sur le plus récent) :
        1. workspace/solution.py                (canonique)
        2. workspace/{function_name}.py         (nom de fonction)
        3. workspace/{task_id}.py               (nom de tâche)
        4. Scan non-récursif : .py à la racine qui contient
           def {function_name} ou class {class_name}
        5. Échec explicite : retourne "" + log un warning

    Args:
        workspace     : racine du workspace
        function_name : nom de la fonction attendue (peut être vide)
        class_name    : nom de la classe attendue (peut être vide)
        task_id       : id de la tâche (peut être vide)

    Returns:
        Contenu du fichier trouvé, ou "" si rien trouvé.
    """
    if not workspace.exists():
        logger.warning("Workspace does not exist: %s", workspace)
        return ""

    # 1. workspace/solution.py
    solution = workspace / "solution.py"
    if solution.is_file():
        content = _safe_read(solution)
        if content and _contains_definition(content, function_name, class_name):
            return content

    # 2. workspace/{function_name}.py
    if function_name:
        fn_file = workspace / f"{function_name}.py"
        if fn_file.is_file():
            content = _safe_read(fn_file)
            if content and _contains_definition(content, function_name, class_name):
                return content

    # 3. workspace/{task_id}.py
    if task_id:
        task_file = workspace / f"{task_id}.py"
        if task_file.is_file():
            content = _safe_read(task_file)
            if content and _contains_definition(content, function_name, class_name):
                return content

    # 4. Scan non-récursif des .py à la racine
    if function_name or class_name:
        for py_file in sorted(workspace.glob("*.py")):
            content = _safe_read(py_file)
            if content and _contains_definition(content, function_name, class_name):
                return content

    logger.warning(
        "No solution found in workspace=%s for function=%r class=%r task=%r",
        workspace, function_name, class_name, task_id,
    )

    return ""


# ---------------------------------------------------------------------------
# EXTRACTION DU CODE — MULTI-FICHIERS
# ---------------------------------------------------------------------------


def find_all_files_in_workspace(
    workspace: Path,
) -> dict[str, str]:
    """
    Collecte TOUS les fichiers .py du workspace (non-récursif).

    Utile pour les tâches multi-fichiers (refactor_split, etc.)
    où le code produit est réparti sur plusieurs fichiers.

    Args:
        workspace : racine du workspace

    Returns:
        dict {nom_fichier: contenu}. Vide si aucun .py trouvé.
        Les fichiers non lisibles sont silencieusement ignorés.
    """
    if not workspace.exists():
        logger.warning("Workspace does not exist: %s", workspace)
        return {}

    files: dict[str, str] = {}

    for py_file in sorted(workspace.glob("*.py")):
        if not py_file.is_file():
            continue
        content = _safe_read(py_file)
        if content:
            files[py_file.name] = content

    if not files:
        logger.warning(
            "No .py files found in workspace=%s", workspace
        )

    return files


def _format_multi_files_for_scoring(
    files: dict[str, str],
) -> str:
    """
    Concatène les fichiers multi-fichiers en une string
    lisible pour le scoring (le scorer analyse du texte).

    Les fichiers sont séparés par des marqueurs explicites
    pour permettre une inspection visuelle.
    """
    parts = []
    for name in sorted(files.keys()):
        parts.append(f"# === {name} ===\n{files[name]}")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# HELPERS DE LECTURE
# ---------------------------------------------------------------------------


def _safe_read(path: Path) -> str:
    """Lit un fichier, retourne "" en cas d'erreur."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("Cannot read %s: %s", path, exc)
        return ""


def _contains_definition(content: str, function_name: str, class_name: str) -> bool:
    """Vérifie si le contenu contient la fonction/classe attendue."""
    if function_name and f"def {function_name}" in content:
        return True
    if class_name and f"class {class_name}" in content:
        return True
    return not function_name and not class_name


# ---------------------------------------------------------------------------
# WORKFLOW — CONTEXTE D'AUDIT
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


# ---------------------------------------------------------------------------
# WORKFLOW — ÉCRITURE DES FICHIERS INITIAUX
# ---------------------------------------------------------------------------


def _write_initial_files(
    workspace: Path,
    task: dict[str, Any],
) -> None:
    """
    Écrit les fichiers initiaux dans le workspace.

    Deux modes supportés :
        - initial_code : mono-fichier (rétrocompat) → solution.py
        - initial_files : multi-fichiers → {rel_path: content}

    Les chemins sont validés : refus des évasions hors workspace.
    """
    # --- 1a. initial_code (mono-fichier, rétrocompat) ---
    # Note : on crée TOUJOURS solution.py pour les tâches mono-fichier
    # (même si initial_code est vide). Sinon le LLM crée un fichier
    # avec un autre nom (ex: fibonacci.py) et le test externe qui
    # importe solution.py échoue.
    initial_code = task.get("initial_code")
    has_initial_files = bool(task.get("initial_files"))
    if initial_code is not None and not has_initial_files:
        (workspace / "solution.py").write_text(
            initial_code or "# TODO: implement\n",
            encoding="utf-8",
        )

    # --- 1b. initial_files (multi-fichiers) ---
    initial_files = task.get("initial_files") or {}
    if not isinstance(initial_files, dict):
        return

    workspace_resolved = workspace.resolve()
    for rel_path, content in initial_files.items():
        if not isinstance(rel_path, str) or not isinstance(content, str):
            logger.warning(
                "Invalid initial_files entry: %r", rel_path
            )
            continue

        target = (workspace / rel_path).resolve()
        if not str(target).startswith(str(workspace_resolved)):
            logger.warning(
                "Rejecting path outside workspace: %s", rel_path
            )
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        logger.debug(
            "Wrote initial file: %s (%d bytes)",
            rel_path, len(content),
        )


# ---------------------------------------------------------------------------
# WORKFLOW — EXTRACTION DU CODE (multi-fichiers vs mono-fichier)
# ---------------------------------------------------------------------------


@dataclass
class _ExtractionResult:
    """
    Résultat de l'extraction du code produit par l'orchestrateur.

    Invariant : soit `error` est défini (et les autres champs sont
    vides), soit `code_step` est défini (jamais None).
    """

    code: str = ""
    extra_files: Optional[dict[str, str]] = None
    code_step: Optional[WorkflowStep] = None
    error: Optional[str] = None


def _extract_solution(
    workspace: Path,
    task: dict[str, Any],
    task_id: str,
) -> _ExtractionResult:
    """
    Extrait le code produit : mode multi-fichiers en priorité,
    fallback mono-fichier.

    Returns:
        _ExtractionResult avec code/extra_files/code_step
        OU error si rien trouvé.
    """
    expected = task.get("expected", {}) or {}
    function_name = expected.get("function_name", "")
    class_name = expected.get("class_name", "")

    # Essai 1 : mode multi-fichiers
    multi_files = find_all_files_in_workspace(workspace)

    if multi_files:
        logger.info(
            "🔍 [BENCH] Multi-fichiers détecté : %d fichier(s) — %s",
            len(multi_files), list(multi_files.keys()),
        )
        return _ExtractionResult(
            code="",
            extra_files=multi_files,
            code_step=WorkflowStep(
                "coder",
                code=_format_multi_files_for_scoring(multi_files),
            ),
        )

    # Essai 2 : mono-fichier (comportement historique)
    code = find_solution_in_workspace(
        workspace,
        function_name=function_name,
        class_name=class_name,
        task_id=task_id,
    )

    if not code:
        return _ExtractionResult(
            error="Aucun code produit par l'orchestrateur",
        )

    return _ExtractionResult(
        code=code,
        extra_files=None,
        code_step=WorkflowStep("coder", code=code),
    )


# ---------------------------------------------------------------------------
# WORKFLOW — POINT D'ENTRÉE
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

    # Snapshot des fichiers existants AVANT la tâche
    files_before = _snapshot_files(workspace)

    # --- 0. Nettoyer solution.py avant (au cas où) ---
    # Note : on ne supprime QUE solution.py pour préserver
    # les éventuels fichiers préexistants du workspace.
    # Les fichiers multi-fichiers (initial_files) écraseront
    # les fichiers existants de toute façon.
    solution_path = workspace / "solution.py"
    if solution_path.exists():
        solution_path.unlink()


    with measure_power() as power_total:
        try:
            # --- 1. Écrire les fichiers initiaux ---
            _write_initial_files(workspace, task)

            # --- 2. Prompt ---
            description = task.get("description", "") or task.get("user_prompt", "")
            prompt = description

            # --- 3. Lancer l'orchestrateur ---
            try:
                ctx = orchestrator.context_factory.create(prompt)

                start = time.perf_counter()
                result, meta = await orchestrator.handle_with_meta(ctx)
                _elapsed = time.perf_counter() - start
            except Exception as exc:  # noqa: BLE001
                error = f"{type(exc).__name__}: {exc}"
                return WorkflowResult(
                    task_id=task_id,
                    score=score,
                    steps=steps,
                    error=error,
                )

            # Phase 5 — instrumentation : extraire les flags d'agents du meta
            meta_agents = {
                "architect_used": bool(meta.get("architect_used", False)),
                "analysis_used": bool(meta.get("analysis_used", False)),
                "debugger_used": meta.get("debug_result") is not None,
                "reviewer_used": meta.get("review_result") is not None,
                "timeline": list(meta.get("timeline", [])),
            }
            logger.info(
                "🧪 [BENCH] task=%s agents_used=%s",
                task_id,
                {k: v for k, v in meta_agents.items() if k != "timeline"},
            )

            # --- 4. Enregistrer l'étape orchestrateur ---
            orch_step = WorkflowStep(STEP_ORCH, code=str(result)[:500])
            steps.append(orch_step)

            # --- 5. Extraire le code produit ---
            extraction = _extract_solution(
                workspace=workspace,
                task=task,
                task_id=task_id,
            )

            if extraction.error:
                steps.append(WorkflowStep("no_code", code=""))
                score = score_workflow(steps, task)
                return WorkflowResult(
                    task_id=task_id,
                    score=score,
                    steps=steps,
                    error=extraction.error,
                )

            # Garantie d'invariant : code_step n'est jamais None
            # quand extraction.error est None (voir _extract_solution).
            if extraction.code_step is None:
                error = "Internal error: extraction returned no code_step"
                return WorkflowResult(
                    task_id=task_id,
                    score=score,
                    steps=steps,
                    error=error,
                )

            code = extraction.code
            extra_files = extraction.extra_files
            code_step = extraction.code_step
            steps.append(code_step)

            # --- 6. Tests par défaut + tests externes ---
            tests = _build_default_tests(task, code)
            tests_step = WorkflowStep(STEP_TESTER, code=tests)
            steps.append(tests_step)

            external_tests = load_external_tests(task)

            # --- 7. Sandbox (2 runs pytest : LLM + externes) ---
            sandbox: SandboxResult = await run_code(
                code,
                tests,
                external_tests,
                timeout_s=sandbox_timeout_s,
                extra_files=extra_files,
            )
            code_step.sandbox = sandbox

            # Diagnostic : si les external_tests échouent, logguer la sortie
            # pour comprendre POURQUOI (import error, assertion, syntaxe).
            if sandbox.external_passed is False:
                logger.warning(
                    "🔴 [BENCH] external_tests ON ÉCHOUÉ :\n"
                    "  external_error = %s\n"
                    "  external_output (tronqué 2000 chars) :\n%s",
                    sandbox.external_error,
                    (sandbox.external_output or "")[:2000],
                )

            # --- 8. Scorer ---
            task_for_score = dict(task)
            task_for_score["_generated_tests"] = tests
            task_for_score["_reviewer_verdict"] = None
            task_for_score["_meta_agents"] = meta_agents  # Phase 5

            score = score_workflow(steps, task_for_score)

            # Phase 5 — audit run (utilise OrchRunContext, jusqu'ici mort)
            run_ctx = OrchRunContext(
                workspace=workspace,
                prompt=prompt,
                result=result,
                meta=meta,
                elapsed_s=_elapsed,
            )
            logger.debug("🧪 [BENCH] run_ctx=%s", run_ctx.to_dict())

        finally:
            # Nettoyer UNIQUEMENT les fichiers créés par cette tâche
            _cleanup_new_files(workspace, files_before)

    # ✅ Après le with : injecter la mesure complète dans le score
    score.total_power_wh = power_total.total_wh
    score.power_details = power_total.to_dict()


    return WorkflowResult(
        task_id=task_id,
        score=score,
        steps=steps,
        error=error,
    )


# ---------------------------------------------------------------------------
# SNAPSHOT / CLEANUP
# ---------------------------------------------------------------------------


def _snapshot_files(workspace: Path) -> set[Path]:
    """Retourne l'ensemble des fichiers présents à la racine du workspace."""
    if not workspace.exists():
        return set()
    return {p for p in workspace.iterdir() if p.is_file()}


def _cleanup_new_files(workspace: Path, files_before: set[Path]) -> None:
    """Supprime les fichiers créés après le snapshot."""
    if not workspace.exists():
        return
    files_after = {p for p in workspace.iterdir() if p.is_file()}
    new_files = files_after - files_before
    for path in new_files:
        try:
            path.unlink()
            logger.info("Cleaned up: %s", path)
        except OSError as exc:
            logger.warning("Cannot clean up %s: %s", path, exc)


# ---------------------------------------------------------------------------
# TESTS PAR DÉFAUT
# ---------------------------------------------------------------------------


def _build_default_tests(task: dict[str, Any], code: str) -> str:
    """
    Génère des tests pytest basiques à partir de expected.

    Supporte :
        - function_name  : fonction top-level
        - class_name     : classe top-level
        - method_name    : méthode dans une classe (nécessite class_name)
    """
    expected = task.get("expected", {}) or {}
    function_name = expected.get("function_name", "")
    class_name = expected.get("class_name", "")
    method_name = expected.get("method_name", "")

    lines = ["from solution import *"]

    # Cas 1 : méthode dans une classe
    if class_name and method_name:
        lines.append(f"def test_{class_name}_{method_name}_exists():")
        lines.append(f"    instance = {class_name}()")
        lines.append(f"    assert callable(getattr(instance, '{method_name}', None))")
        return "\n".join(lines)

    # Cas 2 : classe seule
    if class_name:
        lines.append(f"def test_{class_name}_exists():")
        lines.append(f"    assert {class_name} is not None")
        return "\n".join(lines)

    # Cas 3 : fonction top-level
    if function_name:
        lines.append(f"def test_{function_name}_exists():")
        lines.append(f"    assert callable({function_name})")
        return "\n".join(lines)

    # Cas 4 : rien de spécifié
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
