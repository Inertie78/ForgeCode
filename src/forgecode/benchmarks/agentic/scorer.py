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

# Poids du score_final — VERSION SANS quality (tâches historiques)
# Score identique à celui d'avant l'introduction du quality gate.
WEIGHT_SANDBOX        = 0.40  # critère principal : les tests du LLM passent
WEIGHT_EXTERNAL_TESTS = 0.40  # vérité terrain : les tests externes passent
WEIGHT_TESTS_COUNT    = 0.10  # respect de la spec (min_tests)
WEIGHT_NAMING         = 0.05  # respect du nom de fonction/classe attendu
WEIGHT_TYPES          = 0.05  # présence de type hints / docstring

# Poids du score_final — VERSION AVEC quality (opt-in via expected.quality)
# La dimension qualité remplace 25% du poids total.
WEIGHT_QUALITY          = 0.25  # pylint + xenon (NOUVEAU)
WEIGHT_SANDBOX_Q        = 0.30  # ajusté
WEIGHT_EXTERNAL_TESTS_Q = 0.30  # ajusté
WEIGHT_TESTS_COUNT_Q    = 0.05  # ajusté
WEIGHT_NAMING_Q         = 0.05  # inchangé
WEIGHT_TYPES_Q          = 0.05  # inchangé

# Alerte de régression : pylint baisse de plus de ce seuil
QUALITY_REGRESSION_THRESHOLD = 0.5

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
# QUALITY METRICS
# ---------------------------------------------------------------------------


@dataclass
class QualityMetrics:
    """
    Métriques qualité mesurées avant/après le workflow.

    Alimenté par workflow_orch (via task["_quality_metrics"]).
    Optional : absence → score qualité non applicable.
    """

    pylint_before: Optional[float] = None
    pylint_after: Optional[float] = None
    xenon_rank_before: Optional[str] = None
    xenon_rank_after: Optional[str] = None

    @property
    def pylint_delta(self) -> Optional[float]:
        """Différence pylint after - before, None si incomplet."""
        if self.pylint_before is None or self.pylint_after is None:
            return None
        return round(self.pylint_after - self.pylint_before, 3)

    @property
    def improved(self) -> bool:
        """True si le pylint s'est amélioré de > 0.5."""
        delta = self.pylint_delta
        return delta is not None and delta > QUALITY_REGRESSION_THRESHOLD

    @property
    def regressed(self) -> bool:
        """True si le pylint a baissé de > 0.5."""
        delta = self.pylint_delta
        return delta is not None and delta < -QUALITY_REGRESSION_THRESHOLD

    @property
    def complexity_introduced(self) -> bool:
        """True si la complexité a augmenté (rank after > rank before)."""
        if self.xenon_rank_before is None or self.xenon_rank_after is None:
            return False
        try:
            before = "ABCDEF".index(self.xenon_rank_before)
            after = "ABCDEF".index(self.xenon_rank_after)
        except ValueError:
            return False
        return after > before

    @property
    def score(self) -> float:
        """
        Score [0, 1] de la dimension qualité.

        Règles :
            1.0 : pylint_after >= 10.0 ET xenon_after <= B
            0.5 : un seul des deux critères satisfait
            0.0 : aucun (ou données manquantes)
        """
        if self.pylint_after is None or self.xenon_rank_after is None:
            return 0.0

        pylint_ok = self.pylint_after >= 10.0
        xenon_ok = self.xenon_rank_after in ("A", "B")

        if pylint_ok and xenon_ok:
            return 1.0
        if pylint_ok or xenon_ok:
            return 0.5
        return 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "pylint_before": self.pylint_before,
            "pylint_after": self.pylint_after,
            "pylint_delta": self.pylint_delta,
            "xenon_rank_before": self.xenon_rank_before,
            "xenon_rank_after": self.xenon_rank_after,
            "improved": self.improved,
            "regressed": self.regressed,
            "complexity_introduced": self.complexity_introduced,
            "score": self.score,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "QualityMetrics | None":
        """Reconstruit un QualityMetrics depuis un dict, None si vide."""
        if not isinstance(data, dict) or not data:
            return None
        return cls(
            pylint_before=data.get("pylint_before"),
            pylint_after=data.get("pylint_after"),
            xenon_rank_before=data.get("xenon_rank_before"),
            xenon_rank_after=data.get("xenon_rank_after"),
        )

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
class WorkflowScore: # pylint: disable=too-many-instance-attributes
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

    # --- Phase 6 : qualité (dimension pylint/xenon) ---
    quality_metrics: Optional[QualityMetrics] = None
    quality_regression: bool = False
    complexity_introduced: bool = False
    quality_improved: bool = False

    # --- Coût ---
    turns: int = 0
    total_time_s: float = 0.0
    total_tokens: int = 0
    total_power_wh: float = 0.0           # ← NOUVEAU
    power_details: Optional[dict] = None  # ← NOUVEAU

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
            "total_power_wh": self.total_power_wh,           # ← NOUVEAU
            "power_details": self.power_details,             # ← NOUVEAU
            "quality_metrics": (
                self.quality_metrics.to_dict()
                if self.quality_metrics is not None
                else None
            ),
            "quality_regression": self.quality_regression,
            "complexity_introduced": self.complexity_introduced,
            "quality_improved": self.quality_improved,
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
    external_score: Optional[float],
    expected: dict[str, Any],
) -> float:
    """
    Score [0, 1] des tests externes (vérité terrain).

    Contrat :
        - expected.external_tests absent ou vide → 0.0 (pénalité)
        - external_score disponible → ratio granulaire [0, 1]
        - sinon, fallback binaire sur external_passed
        - external_passed=None ET external_score=None → 0.0

    Args:
        external_passed : booléen binaire (legacy / fallback)
        external_score  : ratio [0, 1] calculé par le sandbox (granulaire)
        expected        : dict de la tâche (clé 'external_tests')

    Returns:
        Score [0, 1].
    """
    ext = expected.get("external_tests")
    if not ext:
        return 0.0

    # Priorité : ratio granulaire si disponible (#31-bis)
    if external_score is not None:
        return max(0.0, min(1.0, external_score))

    # Fallback : binaire historique
    return 1.0 if external_passed else 0.0


def _has_quality_spec(task: dict[str, Any]) -> bool:
    """True si la tâche déclare expected.quality."""
    expected = task.get("expected", {}) or {}
    return isinstance(expected.get("quality"), dict)


def _compute_score_final(
    final_step: Optional[WorkflowStep],
    task: dict[str, Any],
    quality_metrics: Optional[QualityMetrics] = None,
) -> tuple[bool, float]:
    """
    Calcule (success_final, score_final) à partir de l'étape finale.

    Si la tâche déclare expected.quality ET que quality_metrics est
    disponible, la dimension qualité est activée (25% du poids).
    Sinon, les poids historiques sont utilisés (rétrocompat stricte).
    """
    if final_step is None or final_step.sandbox is None:
        return False, 0.0

    expected = task.get("expected", {}) or {}
    sandbox = final_step.sandbox
    code = final_step.code or ""
    tests = task.get("_generated_tests", "") or ""

    c_sandbox = 1.0 if sandbox.passed else 0.0
    c_external = _score_external_tests(
        sandbox.external_passed,
        sandbox.external_score,
        expected,
    )
    c_tests = _score_tests_count(code, tests, expected)
    c_naming = _score_naming(code, expected)
    c_types = _score_types(code)

    # Activer la dimension qualité si (a) la tâche la déclare et
    # (b) les métriques sont disponibles.
    use_quality = _has_quality_spec(task) and quality_metrics is not None

    if use_quality:
        c_quality = quality_metrics.score  # type: ignore[union-attr]
        score = (
            WEIGHT_SANDBOX_Q          * c_sandbox
            + WEIGHT_EXTERNAL_TESTS_Q * c_external
            + WEIGHT_QUALITY          * c_quality
            + WEIGHT_TESTS_COUNT_Q    * c_tests
            + WEIGHT_NAMING_Q         * c_naming
            + WEIGHT_TYPES_Q          * c_types
        )
    else:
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

def _compute_quality_fields(
    quality_metrics: Optional[QualityMetrics],
) -> dict[str, Any]:
    """Prépare les 4 champs qualité pour WorkflowScore."""
    return {
        "quality_metrics": quality_metrics,
        "quality_regression": bool(
            quality_metrics and quality_metrics.regressed
        ),
        "complexity_introduced": bool(
            quality_metrics and quality_metrics.complexity_introduced
        ),
        "quality_improved": bool(
            quality_metrics and quality_metrics.improved
        ),
    }

def score_workflow(
    steps: list[WorkflowStep],
    task: dict[str, Any],
    *,
    threshold: float = DEFAULT_THRESHOLD,
) -> WorkflowScore:
    """..."""
    if not steps:
        return WorkflowScore()

    # Étape finale = dernière étape avec une sandbox
    final_step: Optional[WorkflowStep] = None
    for step in steps:
        if step.sandbox is not None:
            final_step = step

    quality_metrics = QualityMetrics.from_dict(
        task.get("_quality_metrics")
    )

    success_final, score_final = _compute_score_final(
        final_step, task, quality_metrics,
    )

    errors_found, errors_fixed = _compute_errors(steps)
    false_positives = _compute_false_positives(steps)

    total_time_s = sum(
        s.sandbox.duration_s for s in steps if s.sandbox is not None
    )
    total_tokens = int(task.get("_total_tokens", 0) or 0)

    # ✅ NOUVEAU : priorité à la mesure du workflow complet
    # (LLM + sandbox), fallback sur la somme des sandbox
    total_power_wh = float(task.get("_total_power_wh", 0.0))
    power_details = task.get("_power_details")

    # Fallback : si le workflow n'a pas été mesuré, sommer les sandbox
    if not total_power_wh:
        total_power_wh = sum(
            s.sandbox.power_wh or 0.0
            for s in steps
            if s.sandbox is not None
        )
        for step in steps:
            if step.sandbox and step.sandbox.power_details:
                power_details = step.sandbox.power_details
                break

    # Détail par étape (ajouter power_wh)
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
            entry["power_wh"] = step.sandbox.power_wh           # ← NOUVEAU
            entry["power_details"] = step.sandbox.power_details # ← NOUVEAU
        details.append(entry)

    reviewer_signals = _compute_reviewer_signals(
        task.get("_reviewer_verdict"),
        success_final,
        final_step,
    )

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
        total_power_wh=total_power_wh,       # ← NOUVEAU
        power_details=power_details,         # ← NOUVEAU
        details=details,
        **reviewer_signals,
        **agents_used,
        **_compute_quality_fields(quality_metrics),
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
    "QualityMetrics",
    "WEIGHT_QUALITY",
    "WEIGHT_SANDBOX_Q",
    "WEIGHT_EXTERNAL_TESTS_Q",
    "WEIGHT_TESTS_COUNT_Q",
    "WEIGHT_NAMING_Q",
    "WEIGHT_TYPES_Q",
    "QUALITY_REGRESSION_THRESHOLD",
]
