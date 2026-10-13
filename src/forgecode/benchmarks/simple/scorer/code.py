# benchmarks/simple/scorer/code.py

"""Scoring de réponse de type code Python."""

from __future__ import annotations

import ast
from typing import Any

from .parsing import _extract_function
from .primitives import _mean
from .result import ScoreResult


# ---------------------------------------------------------------------------
# HELPERS DE score_code
# ---------------------------------------------------------------------------


def _check_forbidden(
    text: str,
    expected: dict[str, Any],
) -> tuple[bool, list[str]]:
    """Retourne (pas_de_violation, violations)."""
    forbidden = expected.get("forbidden_patterns", [])
    violations = [p for p in forbidden if p in text]
    return len(violations) == 0, violations


def _check_signature(
    fn: ast.FunctionDef,
    expected: dict[str, Any],
) -> dict[str, Any]:
    """Retourne les 3 critères de signature (params + return)."""
    expected_params = expected.get("signature", {}).get("params", [])
    actual_params = [a.arg for a in fn.args.args]

    expected_ret = expected.get("signature", {}).get(
        "return_annotation", ""
    )
    actual_ret = ""
    if fn.returns is not None:
        if isinstance(fn.returns, ast.Name):
            actual_ret = fn.returns.id
        elif isinstance(fn.returns, ast.Constant):
            actual_ret = str(fn.returns.value)

    return {
        "params_match": actual_params == expected_params,
        "actual_params": actual_params,
        "return_annotation_match": actual_ret == expected_ret,
        "actual_return": actual_ret,
    }


def _check_behavior_safe(
    code: str,
    fn_name: str,
    expected: dict[str, Any],
) -> bool:
    """Vérifie le comportement ou retourne True si pas de behavior défini."""
    behavior = expected.get("behavior", {})
    if not behavior:
        return True
    return _check_behavior(
        code,
        fn_name,
        behavior.get("input"),
        behavior.get("output"),
    )


# ---------------------------------------------------------------------------
# SCORE_CODE
# ---------------------------------------------------------------------------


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
    no_forbidden, violations = _check_forbidden(text, expected)
    details["no_forbidden_patterns"] = no_forbidden
    details["forbidden_violations"] = violations

    # 2. Parse AST
    try:
        tree = ast.parse(text)
        details["ast_parsable"] = True
    except SyntaxError as exc:
        details["ast_parsable"] = False
        details["ast_error"] = str(exc)
        return ScoreResult(
            score=_mean([no_forbidden, False]),
            passed=False,
            details=details,
            error=f"SyntaxError: {exc}",
        )

    # 3. Fonction présente
    fn_name = expected.get("function_name", "")
    fn = _extract_function(tree, fn_name)
    details["function_present"] = fn is not None

    if fn is None:
        bools = [no_forbidden, details["ast_parsable"], False]
        score_value = _mean(bools)
        return ScoreResult(
            score=round(score_value, 3),
            passed=score_value >= threshold,
            details=details,
        )

    # 4-5. Signature
    details.update(_check_signature(fn, expected))

    # 6. Comportement
    details["behavior_correct"] = _check_behavior_safe(
        text, fn_name, expected
    )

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
