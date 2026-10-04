# src/forgecode/benchmarks/agentic/tasks/external_tests/architect_refactor.py

# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# benchmarks/agentic/tasks/external_tests/architect_refactor.py

# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task architect_refactor."""

import pytest

from solution import Parser


def test_parser_class_exists():
    assert Parser is not None


def test_parser_default_constructor():
    p = Parser()
    assert p is not None


def test_parser_parse_int():
    p = Parser()
    assert p.parse_int("  42  ") == 42


def test_parser_parse_float():
    p = Parser()
    assert p.parse_float("  3.14  ") == pytest.approx(3.14)


def test_parser_parse_bool():
    p = Parser()
    assert p.parse_bool("YES") is True
    assert p.parse_bool("no") is False
    assert p.parse_bool("1") is True
