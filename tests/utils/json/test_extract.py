# tests/utils/json/test_extract.py

from __future__ import annotations

from forgecode.utils.json.extract import extract_json


# ---------------------------------------------------------------------------
# CAS LIMITES
# ---------------------------------------------------------------------------


def test_none_returns_fallback():
    result = extract_json(None)
    assert result == {
        "approve": False,
        "issues": ["ReviewerAgent returned invalid JSON."],
    }


def test_empty_string_returns_fallback():
    result = extract_json("")
    assert result["approve"] is False


def test_whitespace_only_returns_fallback():
    result = extract_json("   \n\t  ")
    assert result["approve"] is False


def test_non_string_returns_fallback():
    result = extract_json(42)
    assert result["approve"] is False


def test_fallback_is_a_copy():
    """Chaque appel doit retourner une copie, pas la même référence."""
    r1 = extract_json("invalid")
    r2 = extract_json("invalid")
    assert r1 is not r2


# ---------------------------------------------------------------------------
# STRATÉGIE 1 : parse direct
# ---------------------------------------------------------------------------


def test_direct_json_object():
    assert extract_json('{"a": 1}') == {"a": 1}


def test_direct_json_with_nested():
    text = '{"a": {"b": {"c": 2}}}'
    assert extract_json(text) == {"a": {"b": {"c": 2}}}


def test_direct_json_with_array_value():
    text = '{"items": [1, 2, 3]}'
    assert extract_json(text) == {"items": [1, 2, 3]}


# ---------------------------------------------------------------------------
# STRATÉGIE 2 : markdown cleanup
# ---------------------------------------------------------------------------


def test_markdown_json_block():
    text = '```json\n{"a": 1}\n```'
    assert extract_json(text) == {"a": 1}


def test_markdown_plain_block():
    text = '```\n{"a": 1}\n```'
    assert extract_json(text) == {"a": 1}


def test_markdown_with_prefix_text():
    text = 'Voici le résultat:\n```json\n{"a": 1}\n```'
    assert extract_json(text) == {"a": 1}


# ---------------------------------------------------------------------------
# STRATÉGIE 3 : objet simple
# ---------------------------------------------------------------------------


def test_extract_simple_object_from_text():
    text = 'Some text before {"a": 1} and after'
    assert extract_json(text) == {"a": 1}


def test_extract_first_simple_object():
    text = 'before {"a": 1} middle {"b": 2} after'
    # Doit prendre le premier
    assert extract_json(text) == {"a": 1}


# ---------------------------------------------------------------------------
# STRATÉGIE 4 : objet imbriqué
# ---------------------------------------------------------------------------


def test_extract_nested_object_returns_inner():
    """
    Comportement hérité : la stratégie 'objet simple' (regex {…})
    matche le plus petit objet valide, donc l'objet imbriqué intérieur.
    """
    text = 'blabla {"outer": {"inner": 1}} blabla'
    assert extract_json(text) == {"inner": 1}


def test_extract_object_with_nested_but_no_simple():
    """Si l'objet extérieur n'a pas d'accolade, il est retourné."""
    text = 'blabla {"a": "text", "b": [1, 2]} blabla'
    assert extract_json(text) == {"a": "text", "b": [1, 2]}


# ---------------------------------------------------------------------------
# STRATÉGIE 5 : guillemets simples
# ---------------------------------------------------------------------------


def test_fix_single_quotes():
    text = "{'a': 'hello'}"
    assert extract_json(text) == {"a": "hello"}


def test_fix_single_quotes_with_number():
    text = "{'x': 42, 'y': 7}"
    assert extract_json(text) == {"x": 42, "y": 7}


# ---------------------------------------------------------------------------
# FALLBACK
# ---------------------------------------------------------------------------


def test_completely_invalid_returns_fallback():
    result = extract_json("this is not json at all")
    assert result == {
        "approve": False,
        "issues": ["ReviewerAgent returned invalid JSON."],
    }


def test_truncated_json_returns_fallback():
    result = extract_json('{"a": 1, "b":')
    # Le regex simple pourrait matcher {"a": 1, "b": — non, il faut fermer
    assert result["approve"] is False


# ---------------------------------------------------------------------------
# CAS RÉELS
# ---------------------------------------------------------------------------


def test_reviewer_json_response():
    text = '{"approve": true, "issues": []}'
    assert extract_json(text) == {"approve": True, "issues": []}


def test_reviewer_json_in_markdown():
    text = '```json\n{"approve": false, "issues": ["bad"]}\n```'
    result = extract_json(text)
    assert result["approve"] is False
    assert result["issues"] == ["bad"]


def test_architect_json_response():
    text = '```json\n{"goal": "build", "steps": ["a", "b"]}\n```'
    result = extract_json(text)
    assert result["goal"] == "build"
    assert result["steps"] == ["a", "b"]
