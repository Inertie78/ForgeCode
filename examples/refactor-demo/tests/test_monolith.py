# examples/refactor-demo/tests/test_monolith.py

"""Tests de monolith.py — doivent rester verts après refactor."""

from __future__ import annotations

from monolith import process_order


def test_valid_without_coupon() -> None:
    order = {"items": [{"name": "x"}], "total": 10}
    assert process_order(order) == "valid"


def test_valid_with_coupon() -> None:
    order = {
        "items": [{"name": "x"}],
        "total": 20,
        "coupon": {"valid": True, "discount": 5},
    }
    assert process_order(order) == "valid"


def test_invalid_coupon() -> None:
    order = {
        "items": [{"name": "x"}],
        "total": 20,
        "coupon": {"valid": False, "discount": 5},
    }
    assert process_order(order) == "invalid"


def test_invalid_discount_too_high() -> None:
    order = {
        "items": [{"name": "x"}],
        "total": 10,
        "coupon": {"valid": True, "discount": 20},
    }
    assert process_order(order) == "invalid"


def test_invalid_zero_total() -> None:
    order = {"items": [{"name": "x"}], "total": 0}
    assert process_order(order) == "invalid"


def test_empty() -> None:
    order = {"items": [], "total": 10}
    assert process_order(order) == "empty"


def test_error() -> None:
    assert process_order(None) == "error"
