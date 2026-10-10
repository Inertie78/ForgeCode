# tests/tools/system/auto_refactor/test_analyzer.py

"""Tests de l'analyzer auto_refactor."""

from __future__ import annotations

import pytest

from forgecode.tools.system.auto_refactor.analyzer import (
    detect_complex_functions,
)


# ============================================================================
# HELPERS — SOURCES DE TEST
# ============================================================================


# Fonction complexe typique (rank C — 14)
# Reproduit is_valid du monolithe avec 10 if + 3 BoolOp
COMPLEX_FUNCTION = '''
class User:
    """A user."""

    email: str
    name: str
    active: bool = True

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


SIMPLE_FUNCTION = '''
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
'''


# Fonction complexe SANS guards (rank C — 14)
NO_GUARDS = '''
def summarize(items: list) -> str:
    """Summarize a list with multiple conditions."""
    total = 0
    count_pos = 0
    count_neg = 0
    for item in items:
        if item > 0:
            total += item
            count_pos += 1
        elif item < 0:
            total -= item
            count_neg += 1
        else:
            total += 1
    if count_pos > 100:
        return "many positive"
    if count_neg > 100:
        return "many negative"
    if total > 100:
        return "big"
    if total > 10:
        return "medium"
    if total > 0:
        return "small"
    if total == 0:
        return "zero"
    if total < -100:
        return "very negative"
    if total < -10:
        return "negative"
    if count_pos > count_neg:
        return "positive biased"
    if count_neg > count_pos:
        return "negative biased"
    return "tiny negative"
'''


# 1 seul guard → pas assez (rank C — 14)
SINGLE_GUARD = '''
def safe_divide(a: float, b: float) -> float:
    """Divide a by b safely with clamping."""
    if b == 0:
        return 0.0
    result = a / b
    if result > 1000:
        return 1000.0
    if result < -1000:
        return -1000.0
    if result > 100:
        return 100.0
    if result < -100:
        return -100.0
    if result > 10:
        return 10.0
    if result < -10:
        return -10.0
    if result > 1:
        return 1.0
    if result < -1:
        return -1.0
    if result > 0.5:
        return 0.5
    if result < -0.5:
        return -0.5
    if result > 0.1:
        return 0.1
    return result
'''


# ============================================================================
# DÉTECTION DE BASE
# ============================================================================


class TestDetection:
    def test_empty_source(self):
        assert not detect_complex_functions("")

    def test_simple_function_not_detected(self):
        """Une fonction simple (rank A) n'est pas détectée."""
        patterns = detect_complex_functions(SIMPLE_FUNCTION, max_rank="B")
        assert not patterns

    def test_complex_function_detected(self):
        """La fonction complexe (rank C) est détectée."""
        patterns = detect_complex_functions(COMPLEX_FUNCTION, max_rank="B")
        assert len(patterns) == 1
        p = patterns[0]
        assert p.name == "is_valid"
        assert p.qualname == "User.is_valid"
        assert p.rank == "C"
        assert p.complexity >= 11

    def test_no_guards_not_splittable(self):
        """Fonction complexe SANS guards → rank C mais pas splittable."""
        patterns = detect_complex_functions(NO_GUARDS, max_rank="B")
        assert len(patterns) == 1
        p = patterns[0]
        assert p.rank == "C"
        assert p.is_splittable is False
        assert "guard" in (p.skip_reason or "").lower()

    def test_single_guard_not_enough(self):
        """1 seul guard → pas assez pour splitter (min 2)."""
        patterns = detect_complex_functions(SINGLE_GUARD, max_rank="B")
        assert len(patterns) == 1
        p = patterns[0]
        assert p.rank == "C"
        assert p.is_splittable is False
        assert "guard" in (p.skip_reason or "").lower()


# ============================================================================
# PATTERN DÉTECTÉ
# ============================================================================


class TestPattern:
    def test_complex_function_is_splittable(self):
        """La fonction complexe typique est splittable."""
        patterns = detect_complex_functions(COMPLEX_FUNCTION, max_rank="B")
        assert len(patterns) == 1
        p = patterns[0]
        assert p.is_splittable is True
        # Au moins 3 guards identifiés (docstring skipped)
        assert len(p.guards) >= 3
        # Body contient le "parts = ..."
        assert "parts = " in p.body_source
        assert "self.email.split" in p.body_source

    def test_guards_content(self):
        """Les guards détectés contiennent les bonnes conditions."""
        patterns = detect_complex_functions(COMPLEX_FUNCTION, max_rank="B")
        p = patterns[0]
        guard_tests = [g.test_src for g in p.guards]
        # Les 3 premiers guards sont "self.email is None", "@" not in..., len < 5
        assert any("self.email is None" in t for t in guard_tests)
        assert any("'@' not in" in t or '"@" not in' in t for t in guard_tests)
        assert any("len(self.email) < 5" in t for t in guard_tests)

    def test_context_instance_method(self):
        """is_valid est détectée comme méthode d'instance."""
        patterns = detect_complex_functions(COMPLEX_FUNCTION, max_rank="B")
        p = patterns[0]
        assert p.context.is_method is True
        assert p.context.class_name == "User"
        assert p.context.helper_call_prefix == "self."


# ============================================================================
# CONTEXTES
# ============================================================================


class TestContexts:
    def test_top_level_function(self):
        """Fonction top-level → pas de self/cls."""
        source = '''
def complex_fn(x):
    """Complex function."""
    if x < 0:
        return "neg"
    if x > 100:
        return "big"
    if x == 42:
        return "answer"
    if x == 0:
        return "zero"
    if x == 1:
        return "one"
    if x == 2:
        return "two"
    if x == 3:
        return "three"
    if x == 4:
        return "four"
    if x == 5:
        return "five"
    if x == 6:
        return "six"
    return f"other: {x}"
'''
        patterns = detect_complex_functions(source, max_rank="B")
        assert len(patterns) == 1
        p = patterns[0]
        assert p.context.is_method is False
        assert p.context.class_name is None
        assert p.context.helper_call_prefix == ""

    def test_staticmethod(self):
        """@staticmethod → pas de self/cls."""
        source = '''
class Foo:
    @staticmethod
    def complex_fn(x):
        """Complex static method."""
        if x < 0:
            return "neg"
        if x > 100:
            return "big"
        if x == 42:
            return "answer"
        if x == 0:
            return "zero"
        if x == 1:
            return "one"
        if x == 2:
            return "two"
        if x == 3:
            return "three"
        if x == 4:
            return "four"
        if x == 5:
            return "five"
        if x == 6:
            return "six"
        return f"other: {x}"
'''
        patterns = detect_complex_functions(source, max_rank="B")
        assert len(patterns) == 1
        p = patterns[0]
        assert p.context.is_staticmethod is True
        assert p.context.helper_call_prefix == ""

    def test_classmethod(self):
        """@classmethod → cls."""
        source = '''
class Foo:
    @classmethod
    def complex_fn(cls, x):
        """Complex class method."""
        if x < 0:
            return "neg"
        if x > 100:
            return "big"
        if x == 42:
            return "answer"
        if x == 0:
            return "zero"
        if x == 1:
            return "one"
        if x == 2:
            return "two"
        if x == 3:
            return "three"
        if x == 4:
            return "four"
        if x == 5:
            return "five"
        if x == 6:
            return "six"
        return f"other: {x}"
'''
        patterns = detect_complex_functions(source, max_rank="B")
        assert len(patterns) == 1
        p = patterns[0]
        assert p.context.is_classmethod is True
        assert p.context.helper_call_prefix == "cls."


# ============================================================================
# ROBUSTESSE
# ============================================================================


class TestRobustness:
    def test_invalid_python_raises(self):
        """Source invalide → SyntaxError."""
        with pytest.raises(SyntaxError):
            detect_complex_functions("def broken(: pass", max_rank="B")

    def test_multiple_complex_functions(self):
        """Plusieurs fonctions complexes → toutes détectées."""
        source = COMPLEX_FUNCTION + "\n\n" + '''
class Order:
    """An order."""

    def validate(self):
        """Validate order."""
        if not self.user:
            return False
        if not self.products:
            return False
        if self.total < 0:
            return False
        if len(self.products) > 100:
            return False
        if self.discount > 1:
            return False
        if self.discount < 0:
            return False
        if self.total > 1000000:
            return False
        if not isinstance(self.products, list):
            return False
        if any(p.quantity <= 0 for p in self.products):
            return False
        if all(p.price < 0 for p in self.products):
            return False
        if self.user is None:
            return False
        if not self.user.is_valid():
            return False
        return True
'''
        patterns = detect_complex_functions(source, max_rank="B")
        assert len(patterns) == 2
        names = {p.qualname for p in patterns}
        assert names == {"User.is_valid", "Order.validate"}

    def test_max_rank_a(self):
        """max_rank='A' → toutes les fonctions rank B+ sont détectées."""
        source = '''
def medium(x):
    """Medium complexity function."""
    if x < 0:
        return "neg"
    if x > 100:
        return "big"
    if x == 42:
        return "answer"
    if x == 0:
        return "zero"
    if x == 1:
        return "one"
    if x == 2:
        return "two"
    if x == 3:
        return "three"
    return f"other: {x}"
'''
        patterns = detect_complex_functions(source, max_rank="A")
        # rank B → détectée si max_rank=A
        assert len(patterns) == 1
        assert patterns[0].rank == "B"

# ============================================================================
# PATTERN "RÉGIONS" (dette #29-bis)
# ============================================================================

_IS_VALID_CHECK_SOURCE = '''class User:
    def _is_valid_check(self):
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


class TestRegionsPattern:
    """Détection du pattern 'régions' (fallback quand guards consécutifs < 2)."""

    def test_detects_is_valid_check_as_splittable(self):
        """#29-bis : _is_valid_check (cc=11) doit être splittable."""
        patterns = detect_complex_functions(
            _IS_VALID_CHECK_SOURCE, max_rank="B"
        )
        p = next(
            p for p in patterns
            if p.qualname == "User._is_valid_check"
        )
        assert p.complexity == 11
        assert p.rank == "C"
        assert p.is_splittable is True
        assert len(p.regions) >= 2

    def test_regions_are_self_contained(self):
        """#29-bis : chaque région doit pouvoir être extraite telle quelle."""
        patterns = detect_complex_functions(
            _IS_VALID_CHECK_SOURCE, max_rank="B"
        )
        p = next(
            p for p in patterns
            if p.qualname == "User._is_valid_check"
        )
        assert all(len(r.guards) >= 1 for r in p.regions)

    def test_region_helpers_have_low_complexity(self):
        """#29-bis : après split, chaque helper doit être rank A."""
        patterns = detect_complex_functions(
            _IS_VALID_CHECK_SOURCE, max_rank="B"
        )
        p = next(
            p for p in patterns
            if p.qualname == "User._is_valid_check"
        )
        for region in p.regions:
            body = []
            if region.setup_source:
                body.append(region.setup_source)
            for g in region.guards:
                body.append(f"if {g.test_src}:\n    return {g.return_src}")
            body.append("return True")
            region_src = "def _r(self):\n" + "\n".join(
                "    " + ln if ln else ln
                for block in body
                for ln in block.splitlines()
            )
            import ast as _ast  # pylint: disable=import-outside-toplevel
            from forgecode.tools.system.auto_refactor.analyzer import (  # pylint: disable=import-outside-toplevel
                _count_complexity,
            )
            tree = _ast.parse(region_src)
            fn = tree.body[0]
            cc = _count_complexity(fn)
            assert cc <= 5, (
                f"Region with {len(region.guards)} guards has cc={cc}"
            )
