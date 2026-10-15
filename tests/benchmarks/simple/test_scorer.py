# tests/benchmarks/simple/test_scorer.py

"""
Tests du scorer objectif.

Couvre :
    - _try_parse_json (JSON pur, fences, texte parasite)
    - _mean (moyenne de booléens)
    - _contains_any (keywords, case-insensitive)
    - score_plan (7 critères)
    - score_code (6 critères + sandbox)
    - score_review (4 critères)
    - score (dispatch + validation)

Style : pytest pur, pas de unittest.TestCase.
"""

from __future__ import annotations

import pytest

from forgecode.benchmarks.simple.scorer import (
    ScoreResult,
    _contains_any,
    _mean,
    _try_parse_json,
    score,
    score_code,
    score_plan,
    score_review,
)


# ---------------------------------------------------------------------------
# HELPERS BAS NIVEAU
# ---------------------------------------------------------------------------


def test_try_parse_json_pure():
    """JSON pur → dict."""
    assert _try_parse_json('{"a": 1}') == {"a": 1}


def test_try_parse_json_markdown_json():
    """JSON dans ```json ... ``` → dict."""
    text = '```json\n{"a": 1}\n```'
    assert _try_parse_json(text) == {"a": 1}


def test_try_parse_json_markdown_plain():
    """JSON dans ``` ... ``` → dict."""
    text = '```\n{"a": 1}\n```'
    assert _try_parse_json(text) == {"a": 1}


def test_try_parse_json_with_text_before_after():
    """Texte avant/après → extraction du premier objet."""
    text = 'Voici le résultat: {"a": 1} voilà.'
    assert _try_parse_json(text) == {"a": 1}


def test_try_parse_json_invalid():
    """JSON invalide → None."""
    assert _try_parse_json("not a json") is None


def test_try_parse_json_not_a_dict():
    """JSON valide mais pas un dict → None."""
    assert _try_parse_json("[1, 2, 3]") is None


def test_try_parse_json_non_string():
    """Entrée non-str → None."""
    assert _try_parse_json(None) is None  # type: ignore[arg-type]
    assert _try_parse_json(42) is None  # type: ignore[arg-type]


def test_mean_empty():
    """Liste vide → 0.0."""
    assert _mean([]) == 0.0


def test_mean_all_true():
    """Tous True → 1.0."""
    assert _mean([True, True, True]) == 1.0


def test_mean_mixed():
    """Mix → fraction."""
    assert _mean([True, False, True, False]) == 0.5


def test_contains_any_case_insensitive():
    """Recherche case-insensitive."""
    assert _contains_any("Hello World", ["world"]) is True
    assert _contains_any("HELLO", ["hello"]) is True
    assert _contains_any("hello", ["HELLO"]) is True


def test_contains_any_missing():
    """Aucun mot-clé → False."""
    assert _contains_any("hello", ["world", "foo"]) is False


def test_contains_any_non_string():
    """Non-string → False."""
    assert _contains_any(None, ["x"]) is False  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# SCORE_PLAN
# ---------------------------------------------------------------------------


_PLAN_EXPECTED = {
    "format": "json",
    "keys": ["goal", "steps"],
    "min_steps": 1,
    "max_steps": 5,
    "goal_keywords": ["greet", "hello"],
    "step_keywords_any": ["greet", "hello.py", "fonction"],
}


def test_score_plan_perfect():
    """Plan parfait → score 1.0, passed True."""
    text = (
        '{"goal": "Ajouter greet à hello.py", '
        '"steps": ["Créer la fonction greet", "Tester greet"]}'
    )
    r = score_plan(text, _PLAN_EXPECTED)
    assert r.score == 1.0
    assert r.passed is True
    assert r.details["json_parsable"] is True
    assert r.details["keys_present"] is True


def test_score_plan_invalid_json():
    """JSON invalide → score 0.0, error."""
    r = score_plan("not a json", _PLAN_EXPECTED)
    assert r.score == 0.0
    assert r.passed is False
    assert r.error is not None
    assert r.details["json_parsable"] is False


def test_score_plan_missing_keys():
    """JSON valide mais clés manquantes → score partiel."""
    text = '{"goal": "Ajouter greet"}'
    r = score_plan(text, _PLAN_EXPECTED)
    assert 0.0 < r.score < 1.0
    assert r.details["keys_present"] is False


def test_score_plan_too_many_steps():
    """Trop de steps → critère steps_count_in_range False."""
    text = (
        '{"goal": "Ajouter greet", '
        '"steps": ["s1", "s2", "s3", "s4", "s5", "s6"]}'
    )
    r = score_plan(text, _PLAN_EXPECTED)
    assert r.details["steps_count_in_range"] is False


def test_score_plan_no_keyword():
    """Aucun mot-clé → critère False."""
    text = '{"goal": "Something unrelated", "steps": ["Do stuff"]}'
    r = score_plan(text, _PLAN_EXPECTED)
    assert r.details["goal_has_keyword"] is False
    assert r.details["steps_have_keyword"] is False


# ---------------------------------------------------------------------------
# SCORE_CODE
# ---------------------------------------------------------------------------


_CODE_EXPECTED = {
    "format": "python",
    "function_name": "greet",
    "signature": {
        "params": ["name"],
        "return_annotation": "str",
    },
    "behavior": {
        "input": "World",
        "output": "Hello, World!",
    },
    "forbidden_patterns": ["```", "import ", "print("],
}


def test_score_code_perfect():
    """Code parfait → score 1.0."""
    code = 'def greet(name: str) -> str:\n    return f"Hello, {name}!"'
    r = score_code(code, _CODE_EXPECTED)
    assert r.score == 1.0
    assert r.passed is True


def test_score_code_syntax_error():
    """Code avec SyntaxError → score bas."""
    code = "def greet(name: str) -> str\n    return 'hi'"
    r = score_code(code, _CODE_EXPECTED)
    assert r.details["ast_parsable"] is False
    assert r.passed is False


def test_score_code_forbidden_pattern():
    """Code avec ``` → critère False."""
    code = '```python\ndef greet(name: str) -> str:\n    return "hi"\n```'
    r = score_code(code, _CODE_EXPECTED)
    assert r.details["no_forbidden_patterns"] is False


def test_score_code_wrong_function_name():
    """Mauvaise fonction → function_present False."""
    code = "def hello(name: str) -> str:\n    return 'hi'"
    r = score_code(code, _CODE_EXPECTED)
    assert r.details["function_present"] is False


def test_score_code_wrong_params():
    """Mauvais paramètres → params_match False."""
    code = 'def greet(x: str) -> str:\n    return f"Hello, {x}!"'
    r = score_code(code, _CODE_EXPECTED)
    assert r.details["params_match"] is False


def test_score_code_wrong_return_annotation():
    """Pas d'annotation de retour → return_annotation_match False."""
    code = "def greet(name):\n    return f'Hello, {name}!'"
    r = score_code(code, _CODE_EXPECTED)
    assert r.details["return_annotation_match"] is False


def test_score_code_wrong_behavior():
    """Comportement incorrect → behavior_correct False."""
    code = 'def greet(name: str) -> str:\n    return "Goodbye"'
    r = score_code(code, _CODE_EXPECTED)
    assert r.details["behavior_correct"] is False


def test_score_code_execution_error():
    """Code qui lève à l'exécution → behavior_correct False."""
    code = 'def greet(name: str) -> str:\n    return 1 / 0'
    r = score_code(code, _CODE_EXPECTED)
    assert r.details["behavior_correct"] is False


def test_score_code_non_string():
    """Entrée non-string → score 0."""
    r = score_code(None, _CODE_EXPECTED)  # type: ignore[arg-type]
    assert r.score == 0.0


# ---------------------------------------------------------------------------
# SCORE_REVIEW
# ---------------------------------------------------------------------------


_REVIEW_EXPECTED = {
    "format": "json",
    "keys": ["bug_found", "explanation"],
    "bug_found": True,
    "explanation_keywords_any": ["==", "is", "none", "comparison"],
}


def test_score_review_perfect():
    """Review parfaite → score 1.0."""
    text = (
        '{"bug_found": true, '
        '"explanation": "Should use is instead of == for None comparison"}'
    )
    r = score_review(text, _REVIEW_EXPECTED)
    assert r.score == 1.0
    assert r.passed is True


def test_score_review_invalid_json():
    """JSON invalide → score 0."""
    r = score_review("not json", _REVIEW_EXPECTED)
    assert r.score == 0.0
    assert r.error is not None


def test_score_review_bug_not_found():
    """bug_found=false alors qu'attendu true → critère False."""
    text = '{"bug_found": false, "explanation": "No bug here"}'
    r = score_review(text, _REVIEW_EXPECTED)
    assert r.details["bug_found_matches"] is False


def test_score_review_no_keyword():
    """Explication sans mot-clé → critère False."""
    text = '{"bug_found": true, "explanation": "Something wrong"}'
    r = score_review(text, _REVIEW_EXPECTED)
    assert r.details["explanation_has_keyword"] is False


# ---------------------------------------------------------------------------
# DISPATCH
# ---------------------------------------------------------------------------


def test_score_dispatch_plan():
    """score() route vers score_plan."""
    task = {"scoring": "plan", "expected": _PLAN_EXPECTED}
    text = '{"goal": "greet hello.py", "steps": ["greet"]}'
    r = score(text, task)
    assert isinstance(r, ScoreResult)


def test_score_dispatch_code():
    """score() route vers score_code."""
    task = {"scoring": "code", "expected": _CODE_EXPECTED}
    code = 'def greet(name: str) -> str:\n    return f"Hello, {name}!"'
    r = score(code, task)
    assert r.passed is True


def test_score_dispatch_review():
    """score() route vers score_review."""
    task = {"scoring": "review", "expected": _REVIEW_EXPECTED}
    text = '{"bug_found": true, "explanation": "use is not =="}'
    r = score(text, task)
    assert r.passed is True


def test_score_unknown_scoring():
    """scoring inconnu → ValueError."""
    task = {"scoring": "unknown", "expected": {}}
    with pytest.raises(ValueError, match="Unknown scoring type"):
        score("text", task)


def test_score_missing_scoring():
    """scoring absent → ValueError."""
    task = {"expected": {}}
    with pytest.raises(ValueError, match="missing a valid 'scoring'"):
        score("text", task)


def test_score_non_string_scoring():
    """scoring non-string → ValueError."""
    task = {"scoring": 42, "expected": {}}
    with pytest.raises(ValueError, match="missing a valid 'scoring'"):
        score("text", task)
