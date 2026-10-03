# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# benchmarks/agentic/tasks/external_tests/fibonacci.py

# pyright: reportMissingImports=false

"""Tests externes pour la task fibonacci (vérité terrain)."""

from solution import fibonacci


def test_fibonacci_0():
    assert fibonacci(0) == 0


def test_fibonacci_1():
    assert fibonacci(1) == 1


def test_fibonacci_10():
    assert fibonacci(10) == 55


def test_fibonacci_20():
    assert fibonacci(20) == 6765
