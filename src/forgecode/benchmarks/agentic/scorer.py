# benchmarks/agentic/scorer.py

"""
Scorer du benchmark agentique.

Évalue le résultat d'un workflow multi-agents (planner → coder →
tester → debugger → reviewer) selon des critères explicites dérivés
de la spécification de la tâche (`expected`).

Responsabilités :
    - définir WorkflowStep (l'unité d'entrée)
    - définir WorkflowScore (l'unité de sortie)
    - calculer score_final (pondéré, multi-critères vs expected)
    - agréger errors_found / errors_fixed par étape
    - détecter les false_positives (debugger appelé sans raison)

Ne fait pas :
    - exécuter le code (voir sandbox.py)
    - appeler le LLM (voir roles.py)
    - orchestrer le workflow (voir workflow_llm.py)

Design :
    - WorkflowStep est une dataclass minimale (step_name, sandbox)
    - score_final ∈ [0, 1], pondéré multi-critères vs expected
    - poids explicites en constantes (pas de tuning par run)
    - errors_found / errors_fixed par étape (diagnostic, pas global)
    - false_positives = debugger appelé alors que sandbox.passed déjà True
    - external_tests = vérité terrain fournie par le benchmark (40% du score)
    - fallback : score plafonné à 0.3 si pas de external_tests
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional, TypedDict

from forgecode.benchmarks.agentic.sandbox import SandboxResult


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_THRESHOLD = 0.7

# Poids du score_final (explicites, constants, documentés)
WEIGHT_SANDBOX        = 0.4   # critère principal : les tests du LLM passent
WEIGHT_EXTERNAL_TESTS = 0.4   # vérité terrain : les tests externes passent
WEIGHT_TESTS_COUNT    = 0.1   # respect de la spec (min_tests)
WEIGHT_NAMING         = 0.05  # respect du nom de fonction/classe attendu
WEIGHT_TYPES          = 0.05  # présence de type hints / docstring

# Score plafond si aucun test externe n'est fourni (fallback pénalisant)
FALLBACK_NO_EXTERNAL_TESTS_MAX = 0.3

# Noms d'étapes canoniques
STEP_CODER = "coder"
STEP_DEBUGGER = "debugger"

# Regex minimalistes pour détecter type hints / docstrings
_TYPE_HINT_RE = re.compile(r"def\s+\w+\s*\([^)]*:\s*\w+")
_DOCSTRING_RE = re.compile(r'""".+?"""', re.DOTALL)
_CLASS_NAME_RE_TEMPLATE = r"\bclass\s+{name}\b"


# ---------------------------------------------------------------------------
# TYPES AUXILIAIRES (pour le typage des **kwargs du return)
# ---------------------------------------------------------------------------


class _ReviewerSignals(TypedDict):
    """Signaux reviewer calculés à partir du verdict brut."""

    reviewer_verdict: Optional[str]
    reviewer_agrees_with_sandbox: Optional[bool]
    reviewer_false_positive: bool
    reviewer_false_negative: bool


class _AgentsUsed(TypedDict):
    """Flags d'instrumentation des agents (Phase 5)."""

    architect_used: bool
    analysis_used: bool
    debugger_used: bool
    reviewer_used: bool


# ---------------------------------------------------------------------------
# ENTRÉE
# ---------------------------------------------------------------------------


@dataclass
class WorkflowStep:
    """
    Une étape du workflow (coder, tester, debugger, reviewer…).

    Porte ce que le scorer a besoin de savoir : quel rôle, quel code
    a été produit, et (si l'étape a été exécutée en sandbox) le
    résultat de cette exécution.
    """

    step_name: str
    code: str = ""
    sandbox: Optional[SandboxResult] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_name": self.step_name,
            "code": self.code,
            "sandbox": self.sandbox.to_dict() if self.sandbox else None,
        }


# ---------------------------------------------------------------------------
# SORTIE
# ---------------------------------------------------------------------------


@dataclass
class WorkflowScore:
    """
    Score agrégé d'un workflow complet.

    Séparé en 4 sections :
        - résultat final : success_final, score_final
        - diagnostic : errors_found_by_step, errors_fixed_by_step,
          false_positives, reviewer_*
        - coût : turns, total_time_s, total_tokens
        - détail : details (par étape)
    """

    # --- Résultat final ---
    success_final: bool = False
    score_final: float = 0.0

    # --- Diagnostic ---
    errors_found_by_step: dict[str, int] = field(default_factory=dict)
    errors_fixed_by_step: dict[str, int] = field(default_factory=dict)
    false_positives: int = 0

    # --- Diagnostic reviewer ---
    reviewer_verdict: Optional[str] = None
    reviewer_agrees_with_sandbox: Optional[bool] = None
    reviewer_false_positive: bool = False
    reviewer_false_negative: bool = False

    # --- Phase 5 : instrumentation agents ---
    architect_used: bool = False
    analysis_used: bool = False
    debugger_used: bool = False
    reviewer_used: bool = False

    # --- Coût ---
    turns: int = 0
    total_time_s: float = 0.0
    total_tokens: int = 0

    # --- Détail ---
    details: list[dict[str, Any]] = field(default_factory=list)

    # --- Agrégats dérivés (propriétés) ---
    @property
    def errors_found_total(self) -> int:
        return sum(self.errors_found_by_step.values())

    @property
    def errors_fixed_total(self) -> int:
        return sum(self.errors_fixed_by_step.values())

    def to_dict(self) -> dict[str, Any]:
        return {
            "success_final": self.success_final,
            "score_final": round(self.score_final, 3),
            "errors_found_by_step": dict(self.errors_found_by_step),
            "errors_fixed_by_step": dict(self.errors_fixed_by_step),
            "errors_found_total": self.errors_found_total,
            "errors_fixed_total": self.errors_fixed_total,
            "false_positives": self.false_positives,
            "reviewer_verdict": self.reviewer_verdict,
            "reviewer_agrees_with_sandbox": self.reviewer_agrees_with_sandbox,
            "reviewer_false_positive": self.reviewer_false_positive,
            "reviewer_false_negative": self.reviewer_false_negative,
            "architect_used": self.architect_used,
            "analysis_used": self.analysis_used,
            "debugger_used": self.debugger_used,
            "reviewer_used": self.reviewer_used,
            "turns": self.turns,
            "total_time_s": round(self.total_time_s, 3),
            "total_tokens": self.total_tokens,
            "details": list(self.details),
        }


# ---------------------------------------------------------------------------
# SCORING MULTI-CRITÈRES
# ---------------------------------------------------------------------------


def _score_tests_count(code: str, tests: str, expected: dict[str, Any]) -> float:
    """Score [0, 1] du nombre de tests vs min_tests de la spec."""
    min_tests = expected.get("min_tests")
    if not min_tests:
        return 1.0  # pas de spec → neutre

    n_tests = len(re.findall(r"^\s*def\s+test_\w+", tests, re.MULTILINE))
    if n_tests >= min_tests:
        return 1.0
    if n_tests == 0:
        return 0.0
    return n_tests / min_tests


def _score_naming(code: str, expected: dict[str, Any]) -> float:
    """
    Score [0, 1] du nom attendu (fonction OU classe).

    Si expected contient 'function_name', on cherche `def <name>(`.
    Si expected contient 'class_name', on cherche `class <name>`.
    Si les deux, on accepte que l'un des deux matche.
    """
    candidates: list[bool] = []

    fname = expected.get("function_name")
    if fname:
        candidates.append(
            bool(re.search(rf"\bdef\s+{re.escape(fname)}\s*\(", code))
        )

    cname = expected.get("class_name")
    if cname:
        candidates.append(
            bool(re.search(_CLASS_NAME_RE_TEMPLATE.format(name=re.escape(cname)), code))
        )

    if not candidates:
        return 1.0  # pas de spec → neutre
    return 1.0 if any(candidates) else 0.0


def _score_types(code: str) -> float:
    """Score [0, 1] de présence de type hints ou docstring."""
    has_types = bool(_TYPE_HINT_RE.search(code))
    has_doc = bool(_DOCSTRING_RE.search(code))
    if has_types and has_doc:
        return 1.0
    if has_types or has_doc:
        return 0.5
    return 0.0


def _score_external_tests(
    external_passed: Optional[bool],
    expected: dict[str, Any],
) -> float:
    """
    Score [0, 1] des tests externes (vérité terrain).

    Contrat :
        - expected.external_tests absent ou vide → 0.0 (pénalité)
        - expected.external_tests présent + external_passed=True → 1.0
        - expected.external_tests présent + external_passed=False → 0.0
        - expected.external_tests présent + external_passed=None → 0.0
          (config invalide : le fichier n'a pas été chargé)
    """
    ext = expected.get("external_tests")
    if not ext:  # None OU "" → pas de tests externes
        return 0.0
    return 1.0 if external_passed else 0.0


def _compute_score_final(
    final_step: Optional[WorkflowStep],
    task: dict[str, Any],
) -> tuple[bool, float]:
    """
    Calcule (success_final, score_final) à partir de l'étape finale.

    L'étape finale est celle dont la sandbox porte le verdict ultime
    (généralement le dernier coder ou le debugger).
    """
    if final_step is None or final_step.sandbox is None:
        return False, 0.0

    expected = task.get("expected", {}) or {}
    sandbox = final_step.sandbox
    code = final_step.code or ""

    # On a besoin des tests pour le critère min_tests → on les cherche
    # dans details si absents ici. Pour l'instant on utilise la tâche.
    tests = task.get("_generated_tests", "") or ""

    c_sandbox = 1.0 if sandbox.passed else 0.0
    c_external = _score_external_tests(sandbox.external_passed, expected)
    c_tests = _score_tests_count(code, tests, expected)
    c_naming = _score_naming(code, expected)
    c_types = _score_types(code)

    score = (
        WEIGHT_SANDBOX          * c_sandbox
        + WEIGHT_EXTERNAL_TESTS * c_external
        + WEIGHT_TESTS_COUNT    * c_tests
        + WEIGHT_NAMING         * c_naming
        + WEIGHT_TYPES          * c_types
    )

    # Fallback pénalisant : pas de tests externes → score plafonné
    if not expected.get("external_tests"):
        score = min(score, FALLBACK_NO_EXTERNAL_TESTS_MAX)

    return sandbox.passed, round(score, 3)


# ---------------------------------------------------------------------------
# DIAGNOSTIC
# ---------------------------------------------------------------------------


def _compute_errors(
    steps: list[WorkflowStep],
) -> tuple[dict[str, int], dict[str, int]]:
    """
    Calcule errors_found et errors_fixed par étape.

    Une erreur est "trouvée" quand une sandbox existe et échoue.
    Une erreur est "corrigée" quand une sandbox ultérieure passe.
    """
    found: dict[str, int] = {}
    fixed: dict[str, int] = {}

    last_failed_step: Optional[str] = None
    for step in steps:
        if step.sandbox is None:
            continue
        if not step.sandbox.passed:
            found[step.step_name] = found.get(step.step_name, 0) + 1
            last_failed_step = step.step_name
        elif last_failed_step is not None:
            fixed[last_failed_step] = fixed.get(last_failed_step, 0) + 1
            last_failed_step = None

    return found, fixed


def _compute_false_positives(steps: list[WorkflowStep]) -> int:
    """
    Compte les fois où le debugger a été appelé alors que la sandbox
    précédente passait déjà.
    """
    count = 0
    last_passed: Optional[bool] = None

    for step in steps:
        if step.step_name == STEP_DEBUGGER and last_passed is True:
            count += 1
        if step.sandbox is not None:
            last_passed = step.sandbox.passed

    return count


def _compute_reviewer_signals(
    reviewer_verdict: Any,
    success_final: bool,
    final_step: Optional[WorkflowStep],
) -> _ReviewerSignals:
    """Calcule les 4 signaux reviewer à partir du verdict brut."""
    verdict_norm: Optional[str] = (
        reviewer_verdict if reviewer_verdict in ("ok", "ko") else None
    )
    if verdict_norm is None or final_step is None:
        return {
            "reviewer_verdict": verdict_norm,
            "reviewer_agrees_with_sandbox": None,
            "reviewer_false_positive": False,
            "reviewer_false_negative": False,
        }
    agrees = (verdict_norm == "ok") == success_final
    return {
        "reviewer_verdict": verdict_norm,
        "reviewer_agrees_with_sandbox": agrees,
        "reviewer_false_positive": verdict_norm == "ok" and not success_final,
        "reviewer_false_negative": verdict_norm == "ko" and success_final,
    }


def _compute_agents_used(task: dict[str, Any]) -> _AgentsUsed:
    """Extrait les 4 flags d'instrumentation agents de la tâche."""
    meta_agents = task.get("_meta_agents", {}) or {}
    return {
        "architect_used": bool(meta_agents.get("architect_used", False)),
        "analysis_used": bool(meta_agents.get("analysis_used", False)),
        "debugger_used": bool(meta_agents.get("debugger_used", False)),
        "reviewer_used": bool(meta_agents.get("reviewer_used", False)),
    }


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def score_workflow(
    steps: list[WorkflowStep],
    task: dict[str, Any],
    *,
    threshold: float = DEFAULT_THRESHOLD,
) -> WorkflowScore:
    """
    Score un workflow complet à partir de ses étapes.

    Args:
        steps     : étapes du workflow (ordre chronologique)
        task      : spécification de la tâche (issue de tasks/*.json)
        threshold : seuil pour considérer score_final comme "passed"

    Returns:
        WorkflowScore
    """
    if not steps:
        return WorkflowScore()

    # Étape finale = dernière étape avec une sandbox
    final_step: Optional[WorkflowStep] = None
    for step in steps:
        if step.sandbox is not None:
            final_step = step

    success_final, score_final = _compute_score_final(final_step, task)
    errors_found, errors_fixed = _compute_errors(steps)
    false_positives = _compute_false_positives(steps)

    total_time_s = sum(
        s.sandbox.duration_s for s in steps if s.sandbox is not None
    )
    total_tokens = int(task.get("_total_tokens", 0) or 0)

    # Détail par étape
    details: list[dict[str, Any]] = []
    for step in steps:
        entry: dict[str, Any] = {
            "step_name": step.step_name,
            "code_length": len(step.code),
        }
        if step.sandbox is not None:
            entry["sandbox_passed"] = step.sandbox.passed
            entry["sandbox_duration_s"] = round(step.sandbox.duration_s, 3)
            entry["sandbox_timed_out"] = step.sandbox.timed_out
            entry["markdown_stripped"] = step.sandbox.markdown_stripped
            entry["external_passed"] = step.sandbox.external_passed
        details.append(entry)

    # Reviewer : verdict optionnel fourni par le workflow
    reviewer_signals = _compute_reviewer_signals(
        task.get("_reviewer_verdict"),
        success_final,
        final_step,
    )

    # Phase 5 : récupérer les flags agents depuis task_for_score
    agents_used = _compute_agents_used(task)

    return WorkflowScore(
        success_final=success_final,
        score_final=score_final,
        errors_found_by_step=errors_found,
        errors_fixed_by_step=errors_fixed,
        false_positives=false_positives,
        turns=len(steps),
        total_time_s=total_time_s,
        total_tokens=total_tokens,
        details=details,
        **reviewer_signals,
        **agents_used,
    )


__all__ = [
    "WorkflowStep",
    "WorkflowScore",
    "score_workflow",
    "DEFAULT_THRESHOLD",
    "FALLBACK_NO_EXTERNAL_TESTS_MAX",
    "WEIGHT_SANDBOX",
    "WEIGHT_EXTERNAL_TESTS",
    "WEIGHT_TESTS_COUNT",
    "WEIGHT_NAMING",
    "WEIGHT_TYPES",
    "STEP_CODER",
    "STEP_DEBUGGER",
]
