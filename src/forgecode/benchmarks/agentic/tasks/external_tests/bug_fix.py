# benchmarks/agentic/tasks/external_tests/bug_fix.py

# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task bug_fix (add)."""
from solution import add


def test_add_positive():
    assert add(2, 3) == 5


def test_add_zero():
    assert add(0, 0) == 0


def test_add_negative():
    assert add(-1, 1) == 0


def test_add_returns_sum_not_difference():
    # Le bug initial retournait a - b ; doit retourner a + b
    assert add(5, 3) == 8
