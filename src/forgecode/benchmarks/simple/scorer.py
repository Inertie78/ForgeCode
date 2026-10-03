# benchmarks/scorer.py

"""
Scorer objectif pour les tâches de benchmark.

Chaque tâche a un `scoring` dans son JSON :
    - "plan"   → score_plan()
    - "code"   → score_code()
    - "review" → score_review()

Le scorer retourne un ScoreResult avec :
    - score       : float dans [0.0, 1.0]
    - passed      : bool (score >= threshold)
    - details     : dict avec les critères individuels
    - error       : str | None (si exception pendant le scoring)

Design :
    - aucun jugement subjectif
    - critères vérifiables mécaniquement (JSON, AST, keywords)
    - tolérant : une réponse malformée donne score=0.0, pas d'exception
    - chaque critère est un booléen, le score est la moyenne
"""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field
from typing import Any, Optional


# ---------------------------------------------------------------------------
# RÉSULTAT
# ---------------------------------------------------------------------------


@dataclass
class ScoreResult:
    """Résultat d'un scoring."""

    score: float = 0.0
    passed: bool = False
    details: dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "passed": self.passed,
            "details": self.details,
            "error": self.error,
        }


# ---------------------------------------------------------------------------
# HELPERS BAS NIVEAU
# ---------------------------------------------------------------------------


def _try_parse_json(text: str) -> Optional[dict[str, Any]]:
    """
    Tente de parser un JSON depuis un texte LLM.

    Gère :
        - JSON pur
        - JSON entouré de ```json ... ```
        - JSON entouré de ``` ... ```
        - JSON avec du texte avant/après

    Retourne None si aucun JSON valide n'est trouvé.
    """
    if not isinstance(text, str):
        return None

    candidate = text.strip()

    # Retirer les fences markdown
    if candidate.startswith("```json"):
        candidate = candidate[len("```json"):]
    elif candidate.startswith("```"):
        candidate = candidate[len("```"):]
    if candidate.endswith("```"):
        candidate = candidate[: -len("```")]
    candidate = candidate.strip()

    # Tentative directe
    try:
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass

    # Extraction du premier objet JSON équilibré
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            parsed = json.loads(candidate[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, TypeError):
            pass

    return None


def _mean(bools: list[bool]) -> float:
    """Moyenne de booléens → float dans [0.0, 1.0]. 0.0 si liste vide."""
    if not bools:
        return 0.0
    return sum(1 for b in bools if b) / len(bools)


def _contains_any(text: str, keywords: list[str]) -> bool:
    """True si au moins un mot-clé est présent (case-insensitive)."""
    if not isinstance(text, str):
        return False
    lower = text.lower()
    return any(kw.lower() in lower for kw in keywords)


# ---------------------------------------------------------------------------
# SCORER : PLAN
# ---------------------------------------------------------------------------


def score_plan(
    response_text: str,
    expected: dict[str, Any],
    threshold: float = 0.7,
) -> ScoreResult:
    """
    Score une réponse de type plan JSON.

    Critères :
        1. JSON parsable
        2. Clés présentes (goal, steps)
        3. goal est un string non vide
        4. steps est une liste non vide
        5. len(steps) dans [min_steps, max_steps]
        6. goal contient au moins un mot-clé de goal_keywords
        7. au moins un step contient un mot-clé de step_keywords_any
    """
    details: dict[str, Any] = {}

    parsed = _try_parse_json(response_text)
    details["json_parsable"] = parsed is not None

    if parsed is None:
        return ScoreResult(
            score=0.0,
            passed=False,
            details=details,
            error="JSON not parsable",
        )

    keys = expected.get("keys", [])
    details["keys_present"] = all(k in parsed for k in keys)

    goal = parsed.get("goal", "")
    steps = parsed.get("steps", [])

    details["goal_is_nonempty_string"] = (
        isinstance(goal, str) and len(goal.strip()) > 0
    )
    details["steps_is_nonempty_list"] = (
        isinstance(steps, list) and len(steps) > 0
    )

    min_steps = expected.get("min_steps", 1)
    max_steps = expected.get("max_steps", 10)
    details["steps_count_in_range"] = (
        isinstance(steps, list)
        and min_steps <= len(steps) <= max_steps
    )

    goal_kw = expected.get("goal_keywords", [])
    details["goal_has_keyword"] = _contains_any(goal, goal_kw)

    step_kw = expected.get("step_keywords_any", [])
    steps_text = " ".join(str(s) for s in steps) if isinstance(steps, list) else ""
    details["steps_have_keyword"] = _contains_any(steps_text, step_kw)

    bools = [
        details["json_parsable"],
        details["keys_present"],
        details["goal_is_nonempty_string"],
        details["steps_is_nonempty_list"],
        details["steps_count_in_range"],
        details["goal_has_keyword"],
        details["steps_have_keyword"],
    ]

    score_value = _mean(bools)
    return ScoreResult(
        score=round(score_value, 3),
        passed=score_value >= threshold,
        details=details,
    )


# ---------------------------------------------------------------------------
# SCORER : CODE
# ---------------------------------------------------------------------------


def _extract_function(tree: ast.Module, name: str) -> Optional[ast.FunctionDef]:
    """Trouve la FunctionDef de nom `name` dans l'AST."""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def score_code(
    response_text: str,
    expected: dict[str, Any],
    threshold: float = 0.7,
) -> ScoreResult:
    """
    Score une réponse de type code Python.

    Critères :
        1. Aucun forbidden_pattern
        2. ast.parse() OK
        3. Fonction de nom function_name présente
        4. Paramètres conformes (noms + count)
        5. Return annotation conforme
        6. Comportement correct (exécution en sandbox)
    """
    details: dict[str, Any] = {}

    if not isinstance(response_text, str):
        return ScoreResult(score=0.0, passed=False, error="not a string")

    text = response_text.strip()

    # 1. Forbidden patterns
    forbidden = expected.get("forbidden_patterns", [])
    violations = [p for p in forbidden if p in text]
    details["no_forbidden_patterns"] = len(violations) == 0
    details["forbidden_violations"] = violations

    # 2. Parse AST
    try:
        tree = ast.parse(text)
        details["ast_parsable"] = True
    except SyntaxError as exc:
        details["ast_parsable"] = False
        details["ast_error"] = str(exc)
        return ScoreResult(
            score=_mean([details["no_forbidden_patterns"], False]),
            passed=False,
            details=details,
            error=f"SyntaxError: {exc}",
        )

    # 3. Fonction présente
    fn_name = expected.get("function_name", "")
    fn = _extract_function(tree, fn_name)
    details["function_present"] = fn is not None

    if fn is None:
        bools = [details["no_forbidden_patterns"], details["ast_parsable"], False]
        score_value = _mean(bools)
        return ScoreResult(
            score=round(score_value, 3),
            passed=score_value >= threshold,
            details=details,
        )

    # 4. Paramètres
    expected_params = expected.get("signature", {}).get("params", [])
    actual_params = [a.arg for a in fn.args.args]
    details["params_match"] = actual_params == expected_params
    details["actual_params"] = actual_params

    # 5. Return annotation
    expected_ret = expected.get("signature", {}).get("return_annotation", "")
    actual_ret = ""
    if fn.returns is not None:
        if isinstance(fn.returns, ast.Name):
            actual_ret = fn.returns.id
        elif isinstance(fn.returns, ast.Constant):
            actual_ret = str(fn.returns.value)
    details["return_annotation_match"] = actual_ret == expected_ret
    details["actual_return"] = actual_ret

    # 6. Comportement (exécution sandbox)
    behavior = expected.get("behavior", {})
    if behavior:
        input_val = behavior.get("input")
        expected_output = behavior.get("output")
        details["behavior_correct"] = _check_behavior(
            text, fn_name, input_val, expected_output
        )
    else:
        details["behavior_correct"] = True

    bools = [
        details["no_forbidden_patterns"],
        details["ast_parsable"],
        details["function_present"],
        details["params_match"],
        details["return_annotation_match"],
        details["behavior_correct"],
    ]

    score_value = _mean(bools)
    return ScoreResult(
        score=round(score_value, 3),
        passed=score_value >= threshold,
        details=details,
    )


def _check_behavior(
    code: str,
    fn_name: str,
    input_val: Any,
    expected_output: Any,
) -> bool:
    """
    Exécute le code en sandbox et vérifie le comportement.

    Sandbox : namespace vide, pas d'import, exec() isolé.
    Retourne False en cas d'exception.
    """
    namespace: dict[str, Any] = {}
    try:
        exec(code, namespace)  # noqa: S102  # pylint: disable=exec-used
        fn = namespace.get(fn_name)
        if not callable(fn):
            return False
        result = fn(input_val)
        return result == expected_output
    except Exception:
        return False


# ---------------------------------------------------------------------------
# SCORER : REVIEW
# ---------------------------------------------------------------------------


def score_review(
    response_text: str,
    expected: dict[str, Any],
    threshold: float = 0.7,
) -> ScoreResult:
    """
    Score une réponse de type review JSON.

    Critères :
        1. JSON parsable
        2. Clés présentes (bug_found, explanation)
        3. bug_found == expected["bug_found"]
        4. explanation contient un mot-clé de explanation_keywords_any
    """
    details: dict[str, Any] = {}

    parsed = _try_parse_json(response_text)
    details["json_parsable"] = parsed is not None

    if parsed is None:
        return ScoreResult(
            score=0.0,
            passed=False,
            details=details,
            error="JSON not parsable",
        )

    keys = expected.get("keys", [])
    details["keys_present"] = all(k in parsed for k in keys)

    expected_bug_raw = expected.get("bug_found", True)
    expected_bug = bool(expected_bug_raw)

    actual_bug_raw = parsed.get("bug_found")
    actual_bug = actual_bug_raw if isinstance(actual_bug_raw, bool) else None

    details["bug_found_matches"] = actual_bug == expected_bug
    details["actual_bug_found"] = actual_bug

    explanation = parsed.get("explanation", "")
    kw = expected.get("explanation_keywords_any", [])
    details["explanation_has_keyword"] = _contains_any(explanation, kw)

    bools = [
        details["json_parsable"],
        details["keys_present"],
        details["bug_found_matches"],
        details["explanation_has_keyword"],
    ]

    score_value = _mean(bools)
    return ScoreResult(
        score=round(score_value, 3),
        passed=score_value >= threshold,
        details=details,
    )


# ---------------------------------------------------------------------------
# DISPATCH
# ---------------------------------------------------------------------------


_SCORERS = {
    "plan": score_plan,
    "code": score_code,
    "review": score_review,
}


def score(
    response_text: str,
    task: dict[str, Any],
    threshold: float = 0.7,
) -> ScoreResult:
    """
    Dispatch vers le bon scorer selon task["scoring"].

    Lève ValueError si :
        - le champ 'scoring' est absent
        - le champ 'scoring' n'est pas un string non vide
        - le scoring est inconnu
    """
    scoring_raw = task.get("scoring")

    if not isinstance(scoring_raw, str) or not scoring_raw:
        raise ValueError(
            f"Task is missing a valid 'scoring' field (got {scoring_raw!r}). "
            f"Expected one of: {sorted(_SCORERS)}"
        )

    scoring: str = scoring_raw
    fn = _SCORERS.get(scoring)

    if fn is None:
        raise ValueError(
            f"Unknown scoring type: {scoring!r}. "
            f"Expected one of: {sorted(_SCORERS)}"
        )

    expected = task.get("expected", {})
    return fn(response_text, expected, threshold=threshold)


__all__ = [
    "ScoreResult",
    "score",
    "score_plan",
    "score_code",
    "score_review",
]
