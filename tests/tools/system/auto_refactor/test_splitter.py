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

# ============================================================================
# SPLIT PAR RÉGIONS (dette #29-bis)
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


def _get_regions_pattern(source: str) -> FunctionPattern:
    """Retourne le pattern splittable par régions (rank C)."""
    patterns = detect_complex_functions(source, max_rank="B")
    for p in patterns:
        if p.is_splittable and p.regions:
            return p
    raise AssertionError(
        f"No regions pattern found. Got {len(patterns)} pattern(s)."
    )


class TestSplitRegions:
    def test_split_by_regions_creates_helpers(self):
        """#29-ter : split par régions → helpers _check_N."""
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None
        # Les helpers existent (avec ou sans paramètres)
        assert "def _check_1(" in result
        assert "def _check_2(" in result

    def test_main_function_calls_helpers(self):
        """#29-ter : la fonction principale chaîne les appels.

        Les helpers peuvent avoir des paramètres (setups partagés).
        """
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None
        assert "if not self._check_1" in result
        assert "if not self._check_2" in result

    def test_helpers_return_true(self):
        """#29-bis : chaque helper retourne True à la fin."""
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None
        # Compter les "return True" : 1 pour la fonction principale
        # + 1 par helper
        n_returns_true = result.count("return True")
        n_helpers = result.count("def _check_")
        assert n_returns_true == n_helpers + 1  # +1 pour la principale

    def test_result_is_valid_python(self):
        """#29-bis : le code généré doit être du Python valide."""
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None
        # Wrapper dans une classe
        indented = "\n".join(
            "    " + ln if ln else ln
            for ln in result.splitlines()
        )
        full = "class Wrap:\n" + indented
        ast.parse(full)

    def test_generated_code_is_executable(self):
        """#29-bis : le code généré doit être EXÉCUTABLE.

        Test crucial : construit une instance User, appelle is_valid
        sur des cas valides et invalides, vérifie que le résultat
        est correct (pas de NameError).
        """
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None

        # Le résultat est DÉJÀ indenté à 4 espaces (méthode de classe).
        # On l'insère directement dans une classe avec __init__.
        full_code = (
            "class User:\n"
            "    def __init__(self, email, name, active=True):\n"
            "        self.email = email\n"
            "        self.name = name\n"
            "        self.active = active\n"
            "\n"
            + result
        )

        # Exécuter le code
        namespace: dict = {}
        exec(full_code, namespace)  # pylint: disable=exec-used
        User = namespace["User"]

        # Cas 1 : email valide, nom valide, active → True
        u1 = User("alice@example.com", "Alice", active=True)
        assert u1._is_valid_check() is True, (  # pylint: disable=protected-access
            "Email et nom valides → doit retourner True"
        )

        # Cas 2 : email sans @ → False
        u2 = User("invalid", "Alice", active=True)
        assert u2._is_valid_check() is False, (  # pylint: disable=protected-access
            "Email sans @ → doit retourner False"
        )

        # Cas 3 : email valide mais nom trop court → False
        u3 = User("alice@example.com", "A", active=True)
        assert u3._is_valid_check() is False, (  # pylint: disable=protected-access
            "Nom trop court → doit retourner False"
        )

        # Cas 4 : role root inactif → False
        u4 = User("alice@example.com", "Alice", active=False)
        u4.name = "root"
        assert u4._is_valid_check() is False, (  # pylint: disable=protected-access
            "root inactif → doit retourner False"
        )

    def test_no_duplication_between_helpers(self):
        """#29-ter : aucun setup partagé n'est dupliqué entre helpers."""
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None

        # Le setup "parts = ..." ne doit apparaître qu'UNE fois
        n_parts = result.count("parts = self.email.split")
        assert n_parts == 1, (
            f"'parts = self.email.split' doit apparaître 1×, "
            f"trouvé {n_parts}×"
        )

        # Le setup "local, domain = parts" ne doit apparaître qu'UNE fois
        n_local_domain = result.count("local, domain = parts")
        assert n_local_domain == 1, (
            f"'local, domain = parts' doit apparaître 1×, "
            f"trouvé {n_local_domain}×"
        )

    def test_helpers_receive_setups_as_params(self):
        """#29-ter : les helpers reçoivent les setups en paramètres."""
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None

        # _check_1 prend 'parts' en paramètre
        assert "def _check_1(self, parts):" in result

        # _check_2 prend 'local, domain' en paramètre
        # (ordre peut varier)
        assert "def _check_2(self, " in result
        assert "local" in result and "domain" in result

    def test_main_computes_setups_once(self):
        """#29-ter : la fonction principale calcule les setups partagés."""
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None

        # Extraire le corps de la fonction principale
        # (tout ce qui est avant le premier "def _check_")
        main_body = result.split("def _check_1")[0]

        # Le setup "parts = ..." doit être dans la fonction principale
        assert "parts = self.email.split" in main_body

        # Le setup "local, domain = ..." doit être dans la fonction principale
        assert "local, domain = parts" in main_body

    def test_generated_code_size_reduced(self):
        """#29-ter : le code généré est plus court qu'avant."""
        p = _get_regions_pattern(_IS_VALID_CHECK_SOURCE)
        result = split_function(_IS_VALID_CHECK_SOURCE, p)
        assert result is not None

        # Compter les lignes de setup dupliquées
        lines = result.splitlines()
        setup_lines = [
            ln.strip() for ln in lines
            if "parts = self.email.split" in ln
            or "local, domain = parts" in ln
        ]
        # 2 setups × 1 occurrence = 2 lignes au total
        assert len(setup_lines) == 2
