# examples/refactor-demo/monolith.py

"""Fichier monolithique à refactorer (pattern guards)."""

from __future__ import annotations

from typing import Any


def process_order(order: dict[str, Any] | None) -> str:
    """Traite une commande (version monolithique).

    Args:
        order: Dictionnaire avec les clés 'items', 'total', 'coupon'.

    Returns:
        Le statut : "valid", "invalid", "empty", ou "error".
    """
    if order is not None:
        items = order.get("items", [])
        if items:
            total = order.get("total", 0)
            if total > 0:
                coupon = order.get("coupon")
                if coupon is not None:
                    if coupon.get("valid"):
                        discount = coupon.get("discount", 0)
                        if discount > 0:
                            final_total = total - discount
                            if final_total > 0:
                                return "valid"
                            else:
                                return "invalid"
                        else:
                            return "valid"
                    else:
                        return "invalid"
                else:
                    return "valid"
            else:
                return "invalid"
        else:
            return "empty"
    else:
        return "error"


def main() -> int:
    """Point d'entrée CLI."""
    order = {
        "items": [{"name": "book", "price": 10}],
        "total": 20,
        "coupon": {"valid": True, "discount": 5},
    }
    print(f"Statut : {process_order(order)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
