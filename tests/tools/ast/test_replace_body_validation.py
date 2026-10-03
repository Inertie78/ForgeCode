# tests/tools/ast/test_replace_body_validation.py

"""Tests de validation de replace_function_body."""

import pytest

from forgecode.tools.ast.operations.replace import ReplaceMixin


class FakeEditor:
    """Fake editor minimal pour instancier le mixin."""
    pass


class TestReplaceFunctionBodyValidation:
    def test_rejects_class_definition(self):
        """Un body qui contient une classe est rejeté."""
        mixin = ReplaceMixin.__new__(ReplaceMixin)
        with pytest.raises(ValueError, match="contains a class definition"):
            mixin._validate_body_is_a_body(
                "class Circle:\n    def __init__(self, r):\n        self.r = r",
                "area",
            )

    def test_rejects_function_definition(self):
        """Un body qui contient une fonction imbriquée est rejeté."""
        mixin = ReplaceMixin.__new__(ReplaceMixin)
        with pytest.raises(ValueError, match="contains a function definition"):
            mixin._validate_body_is_a_body(
                "def helper():\n    return 42",
                "area",
            )

    def test_accepts_simple_statement(self):
        """Un body simple est accepté."""
        mixin = ReplaceMixin.__new__(ReplaceMixin)
        mixin._validate_body_is_a_body(
            "return 42",
            "area",
        )

    def test_accepts_multiple_statements(self):
        """Un body avec plusieurs instructions est accepté."""
        mixin = ReplaceMixin.__new__(ReplaceMixin)
        mixin._validate_body_is_a_body(
            "x = 1\ny = 2\nreturn x + y",
            "area",
        )

    def test_accepts_indented_body(self):
        """Un body indenté est accepté (textwrap.dedent le normalise)."""
        mixin = ReplaceMixin.__new__(ReplaceMixin)
        mixin._validate_body_is_a_body(
            "    return 42",
            "area",
        )

    def test_rejects_invalid_syntax(self):
        """Un body avec une syntaxe invalide est rejeté."""
        mixin = ReplaceMixin.__new__(ReplaceMixin)
        with pytest.raises(ValueError, match="not valid Python"):
            mixin._validate_body_is_a_body(
                "return 42 +",
                "area",
            )
