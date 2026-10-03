# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# benchmarks/agentic/external_tests/refactor.py

# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task refactor (Circle)."""
import math

from solution import Circle


def test_circle_class_exists():
    assert Circle is not None


def test_circle_init_radius():
    c = Circle(5)
    assert c.radius == 5


def test_circle_area():
    c = Circle(2)
    expected = math.pi * 4
    assert abs(c.area() - expected) < 1e-9


def test_circle_area_zero():
    c = Circle(0)
    assert c.area() == 0.0
