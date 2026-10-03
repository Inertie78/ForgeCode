# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# benchmarks/agentic/tasks/external_tests/api.py

# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task api (parse_json_safe)."""
from solution import parse_json_safe


def test_parse_valid_object():
    assert parse_json_safe('{"a": 1}') == {"a": 1}


def test_parse_invalid_returns_none():
    assert parse_json_safe("not json") is None


def test_parse_empty_string_returns_none():
    assert parse_json_safe("") is None


def test_parse_does_not_raise():
    result = parse_json_safe("{invalid")
    assert result is None
