# benchmarks/agentic/tasks/external_tests/extract_class_with_decorators.py
# pylint: disable=import-error,import-outside-toplevel
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour extract_class_with_decorators.

Vérifie que la classe User avec ses décorateurs (@property, @setter,
@staticmethod) a été correctement extraite dans user.py.
"""

import inspect
import os

import pytest


# ============================================================================
# PROPRIÉTÉS ET SETTERS
# ============================================================================


class TestUserDecorators:
    def test_display_name_property(self):
        """@property display_name retourne le nom formaté."""
        from user import User
        u = User(email="alice@example.com", name="alice")
        assert u.display_name == "Alice"

    def test_display_name_setter(self):
        """@display_name.setter met à jour self.name."""
        from user import User
        u = User(email="alice@example.com", name="alice")
        u.display_name = "bob smith"
        assert u.name == "bob smith"
        assert u.display_name == "Bob Smith"

    def test_display_name_setter_rejects_short(self):
        """@display_name.setter refuse les noms trop courts."""
        from user import User
        u = User(email="alice@example.com", name="alice")
        with pytest.raises(ValueError):
            u.display_name = "x"

    def test_is_active_property(self):
        """@property is_active lit _active."""
        from user import User
        u = User(email="alice@example.com", name="Alice")
        assert u.is_active is True
        u.is_active = False
        assert u.is_active is False

    def test_is_active_setter_coerces_bool(self):
        """@is_active.setter coerce en bool."""
        from user import User
        u = User(email="alice@example.com", name="Alice")
        u.is_active = 1
        assert u.is_active is True
        u.is_active = 0
        assert u.is_active is False

    def test_domain_property_valid(self):
        """@property domain extrait le domaine."""
        from user import User
        u = User(email="alice@example.com", name="Alice")
        assert u.domain == "example.com"

    def test_domain_property_invalid(self):
        """@property domain retourne None si email invalide."""
        from user import User
        u = User(email="invalid", name="Bob")
        assert u.domain is None

    def test_validate_email_static(self):
        """@staticmethod validate_email fonctionne."""
        from user import User
        assert User.validate_email("alice@example.com") is True
        assert User.validate_email("invalid") is False
        assert User.validate_email("a@b") is False
        assert User.validate_email("") is False


# ============================================================================
# DÉCORATEURS PRÉSERVÉS DANS LE SOURCE
# ============================================================================


class TestDecoratorPreservation:
    def test_property_decorators_present(self):
        """Les @property sont présents dans le source extrait."""
        import user as user_mod
        source = inspect.getsource(user_mod.User)
        assert "@property" in source

    def test_setter_decorators_present(self):
        """Les @setter sont présents dans le source extrait."""
        import user as user_mod
        source = inspect.getsource(user_mod.User)
        assert ".setter" in source

    def test_staticmethod_decorator_present(self):
        """Le @staticmethod est présent dans le source extrait."""
        import user as user_mod
        source = inspect.getsource(user_mod.User)
        assert "@staticmethod" in source

    def test_dataclass_decorator_present(self):
        """Le @dataclass est présent dans le source extrait."""
        import user as user_mod
        source = inspect.getsource(user_mod.User)
        assert "@dataclass" in source


# ============================================================================
# SANITY — user.py existe
# ============================================================================


def test_user_file_exists():
    assert os.path.exists("user.py")
