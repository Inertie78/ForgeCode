# tests/tools/system/auto_refactor/test_splitter.py

"""Tests du splitter auto_refactor."""

from __future__ import annotations

import ast

from forgecode.tools.system.auto_refactor.analyzer import (
    FunctionPattern,
    detect_complex_functions,
)
from forgecode.tools.system.auto_refactor.splitter import split_function


# ============================================================================
# SOURCE DE TEST
# ============================================================================


COMPLEX_SOURCE = '''class User:
    """A user."""

    def is_valid(self) -> bool:
        """Check email validity."""
        if self.email is None:
            return False
        if "@" not in self.email:
            return False
        if len(self.email) < 5:
            return False
        parts = self.email.split("@")
        if len(parts) != 2:
            return False
        local, domain = parts
        if not local:
            return False
        if not domain:
            return False
        if "." not in domain:
            return False
        if domain.startswith(".") or domain.endswith("."):
            return False
        if not self.name or len(self.name.strip()) < 2:
            return False
        if not self.active and self.name.lower() == "root":
            return False
        return True
'''


# ============================================================================
# HELPERS
# ============================================================================


def _get_pattern(source: str) -> FunctionPattern:
    """
    Retourne le pattern de la 1ère fonction splittable.

    Raise AssertionError si aucune fonction splittable n'est trouvée.
    """
    patterns = detect_complex_functions(source, max_rank="B")
    for p in patterns:
        if p.is_splittable:
            return p
    raise AssertionError(
        f"No splittable pattern found in source. "
        f"Got {len(patterns)} pattern(s)."
    )


def _split_assert(source: str) -> str:
    """
    Split la 1ère fonction splittable et assert que le résultat
    n'est pas None. Retourne le résultat.
    """
    p = _get_pattern(source)
    result = split_function(source, p)
    assert result is not None, "split_function returned None"
    return result


# ============================================================================
# CAS DE BASE
# ============================================================================


class TestBasicSplit:
    def test_returns_none_if_not_splittable(self):
        """Pattern non splittable → None."""
        source = "def foo():\n    return 1\n"
        p = FunctionPattern(
            name="foo", qualname="foo",
            lineno=1, end_lineno=2,
            complexity=1, rank="A",
            is_splittable=False,
        )
        assert split_function(source, p) is None

    def test_returns_code_for_splittable(self):
        """Pattern splittable → code généré."""
        result = _split_assert(COMPLEX_SOURCE)
        assert len(result) > 0


# ============================================================================
# CONTENU DU CODE GÉNÉRÉ
# ============================================================================


class TestGeneratedCode:
    def test_contains_original_function(self):
        result = _split_assert(COMPLEX_SOURCE)
        assert "def is_valid(self)" in result

    def test_contains_helper_function(self):
        result = _split_assert(COMPLEX_SOURCE)
        # Helper nommé _is_valid_check (retour booléen)
        assert "def _is_valid_check(self)" in result

    def test_guards_kept_in_main(self):
        result = _split_assert(COMPLEX_SOURCE)
        # Les 3 guards doivent être dans la fonction principale
        assert "if self.email is None:" in result
        assert (
            "if '@' not in self.email:" in result
            or 'if "@" not in self.email:' in result
        )

    def test_body_moved_to_helper(self):
        result = _split_assert(COMPLEX_SOURCE)
        # Le corps "parts = self.email.split(...)" est dans le helper
        assert "parts = self.email.split" in result

    def test_call_to_helper_present(self):
        result = _split_assert(COMPLEX_SOURCE)
        assert "return self._is_valid_check()" in result


# ============================================================================
# VALIDITÉ SYNTAXIQUE
# ============================================================================


class TestSyntaxValidity:
    def test_result_is_valid_python(self):
        """Le code généré doit être syntaxiquement valide."""
        result = _split_assert(COMPLEX_SOURCE)
        # Wrapper dans une classe pour valider
        indented = "\n".join(
            "    " + ln if ln else ln
            for ln in result.splitlines()
        )
        full = "class Wrap:\n" + indented
        ast.parse(full)

    def test_indentation_correct(self):
        """L'indentation doit être cohérente."""
        result = _split_assert(COMPLEX_SOURCE)
        # Dans une classe → indent = 4 espaces pour "def"
        for line in result.splitlines():
            if line.strip().startswith("def "):
                assert line.startswith("    def "), (
                    f"Bad indent for: {line!r}"
                )
