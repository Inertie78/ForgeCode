# benchmarks/agentic/tasks/external_tests/refactor_split.py
# pylint: disable=import-error,import-outside-toplevel
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task refactor_split.

Vérifie que le monolithe a été correctement décomposé en
models.py / utils.py / main.py, avec comportement préservé.
"""

import pytest

# ============================================================================
# MODELS.PY — les 3 classes
# ============================================================================


class TestModels:
    def test_user_class_exists(self):
        from models import User
        assert User is not None

    def test_product_class_exists(self):
        from models import Product
        assert Product is not None

    def test_order_class_exists(self):
        from models import Order
        assert Order is not None

    def test_user_is_valid_email(self):
        from models import User
        assert User(email="alice@example.com", name="Alice").is_valid() is True
        assert User(email="not-an-email", name="Bob").is_valid() is False
        assert User(email="a@b", name="Tiny").is_valid() is False

    def test_product_total(self):
        from models import Product
        p = Product(sku="A1", price=10.0, quantity=3)
        assert p.total() == pytest.approx(30.0)

    def test_order_subtotal_and_total(self):
        from models import Order, Product, User
        u = User(email="a@b.com", name="Alice")
        p1 = Product(sku="A1", price=10.0, quantity=2)
        p2 = Product(sku="A2", price=5.0, quantity=4)
        o = Order(user=u, products=[p1, p2], discount=0.1)
        assert o.subtotal() == pytest.approx(40.0)
        assert o.total() == pytest.approx(36.0)

    def test_order_invalid_discount_raises(self):
        from models import Order, Product, User
        u = User(email="a@b.com", name="Alice")
        p = Product(sku="A1", price=10.0, quantity=1)
        with pytest.raises(ValueError):
            Order(user=u, products=[p], discount=1.5).total()


# ============================================================================
# UTILS.PY — les 5 fonctions utilitaires
# ============================================================================


class TestUtils:
    def test_clean_email_exists(self):
        from utils import clean_email
        assert clean_email("  FOO@BAR.COM  ") == "foo@bar.com"
        assert clean_email(None) is None

    def test_slugify_exists(self):
        from utils import slugify
        assert slugify("Hello World!") == "hello-world"
        assert slugify("") == ""

    def test_format_currency_exists(self):
        from utils import format_currency
        assert format_currency(10.5) == "$10.50"
        assert format_currency(-5.0) == "-$5.00"
        assert format_currency(3.14, symbol="€") == "€3.14"

    def test_parse_quantity_exists(self):
        from utils import parse_quantity
        assert parse_quantity("42") == 42
        assert parse_quantity("-1") == 0
        assert parse_quantity("abc") == 0
        assert parse_quantity(None) == 0
        assert parse_quantity("") == 0

    def test_validate_user_exists(self):
        from utils import validate_user
        from models import User
        assert validate_user(User(email="a@b.com", name="Alice")) is True
        assert validate_user(User(email="bad", name="Alice")) is False
        assert validate_user(None) is False
        assert validate_user(User(email="a@b.com", name="X")) is False


# ============================================================================
# MAIN.PY — point d'entrée
# ============================================================================


class TestMain:
    def test_main_importable(self):
        import main
        assert main is not None

    def test_main_uses_models_and_utils(self):
        """main doit dépendre de models et utils (preuve de décomposition)."""
        import main
        import inspect
        source = inspect.getsource(main)
        assert "models" in source or "from models" in source
        assert "utils" in source or "from utils" in source


# ============================================================================
# SANITY — vérifie que le monolithe a bien été supprimé
# ============================================================================


def test_monolith_removed():
    """monolith.py ne doit plus exister (ou être vide de logique)."""
    import os
    # Le fichier peut exister mais ne doit plus contenir les classes
    if os.path.exists("monolith.py"):
        with open("monolith.py", encoding="utf-8") as f:
            content = f.read()
        # Soit supprimé, soit vidé (pas de classes)
        assert "class User" not in content
        assert "class Product" not in content
        assert "class Order" not in content
