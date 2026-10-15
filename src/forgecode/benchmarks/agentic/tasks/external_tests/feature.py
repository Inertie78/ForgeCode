# benchmarks/agentic/tasks/external_tests/feature.py

# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task feature (Calculator)."""
from solution import Calculator


def test_add_still_works():
    calc = Calculator()
    assert calc.add(2, 3) == 5


def test_subtract_exists():
    calc = Calculator()
    assert hasattr(calc, "subtract")


def test_subtract_positive():
    calc = Calculator()
    assert calc.subtract(5, 3) == 2


def test_subtract_negative_result():
    calc = Calculator()
    assert calc.subtract(3, 5) == -2
