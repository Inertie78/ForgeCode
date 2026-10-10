# benchmarks/agentic/tasks/external_tests/refactor_complex_class.py
# pylint: disable=import-error,import-outside-toplevel
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour refactor_complex_class.

Vérifie que shapes.py a été correctement décomposé en
base.py / shapes_impl.py / factory.py, avec héritage ABC préservé.
"""

import math
import os

import pytest


# ============================================================================
# BASE.PY — Shape ABC + ShapeError
# ============================================================================


class TestBase:
    def test_shape_abstract(self):
        """Shape est une ABC non instanciable."""
        from base import Shape
        with pytest.raises(TypeError):
            Shape()

    def test_shape_error_exists(self):
        """ShapeError existe et hérite d'Exception."""
        from base import ShapeError
        assert issubclass(ShapeError, Exception)

    def test_shape_has_abstract_methods(self):
        """Shape définit area + perimeter comme méthodes abstraites."""
        from base import Shape
        assert hasattr(Shape, "area")
        assert hasattr(Shape, "perimeter")


# ============================================================================
# SHAPES_IMPL.PY — Circle, Rectangle, Triangle
# ============================================================================


class TestShapesImpl:
    def test_circle_area_perimeter(self):
        from shapes_impl import Circle
        c = Circle(radius=5)
        assert c.area() == pytest.approx(math.pi * 25)
        assert c.perimeter() == pytest.approx(2 * math.pi * 5)

    def test_rectangle_area_perimeter(self):
        from shapes_impl import Rectangle
        r = Rectangle(width=4, height=6)
        assert r.area() == pytest.approx(24)
        assert r.perimeter() == pytest.approx(20)

    def test_triangle_area_perimeter(self):
        from shapes_impl import Triangle
        t = Triangle(a=3, b=4, c=5)
        assert t.area() == pytest.approx(6)
        assert t.perimeter() == pytest.approx(12)

    def test_invalid_circle_raises(self):
        from base import ShapeError
        from shapes_impl import Circle
        with pytest.raises(ShapeError):
            Circle(radius=-1)

    def test_invalid_rectangle_raises(self):
        from base import ShapeError
        from shapes_impl import Rectangle
        with pytest.raises(ShapeError):
            Rectangle(width=0, height=5)

    def test_invalid_triangle_raises(self):
        from base import ShapeError
        from shapes_impl import Triangle
        with pytest.raises(ShapeError):
            Triangle(a=1, b=2, c=10)  # inégalité triangulaire violée

    def test_inheritance_preserved(self):
        """Circle/Rectangle/Triangle héritent de Shape."""
        from base import Shape
        from shapes_impl import Circle, Rectangle, Triangle
        assert issubclass(Circle, Shape)
        assert issubclass(Rectangle, Shape)
        assert issubclass(Triangle, Shape)


# ============================================================================
# FACTORY.PY — ShapeFactory
# ============================================================================


class TestFactory:
    def test_create_circle(self):
        from factory import ShapeFactory
        s = ShapeFactory.create("circle", radius=5)
        assert s.area() == pytest.approx(math.pi * 25)

    def test_create_rectangle(self):
        from factory import ShapeFactory
        s = ShapeFactory.create("rectangle", width=2, height=3)
        assert s.area() == pytest.approx(6)

    def test_create_triangle(self):
        from factory import ShapeFactory
        s = ShapeFactory.create("triangle", a=3, b=4, c=5)
        assert s.area() == pytest.approx(6)

    def test_create_unknown_raises(self):
        from base import ShapeError
        from factory import ShapeFactory
        with pytest.raises(ShapeError):
            ShapeFactory.create("hexagon", size=1)

    def test_total_area(self):
        from factory import ShapeFactory
        shapes = [
            ShapeFactory.create("circle", radius=1),
            ShapeFactory.create("rectangle", width=2, height=3),
        ]
        assert ShapeFactory.total_area(shapes) == pytest.approx(
            math.pi + 6
        )


# ============================================================================
# SANITY — les 3 fichiers existent
# ============================================================================


def test_target_files_exist():
    assert os.path.exists("base.py")
    assert os.path.exists("shapes_impl.py")
    assert os.path.exists("factory.py")
