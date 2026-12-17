# tests/core/repo_map/test_models.py

"""Tests des modèles de la Repo Map."""

from __future__ import annotations

import dataclasses

import pytest

from forgecode.core.repo_map.models import (
    CallRef,
    RepoMapEdge,
    SymbolNode,
)


def test_symbol_node_frozen() -> None:
    node = SymbolNode(
        file="a.py",
        name="fn",
        kind="function",
        lineno=10,
        signature="def fn(x: int) -> str",
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        node.name = "other"  # type: ignore[misc]


def test_symbol_node_equality() -> None:
    a = SymbolNode("a.py", "fn", "function", 1, "def fn()")
    b = SymbolNode("a.py", "fn", "function", 1, "def fn()")
    assert a == b


def test_symbol_node_kind_literal() -> None:
    # Le Literal doit accepter les trois valeurs documentées.
    for kind in ("function", "class", "method"):
        node = SymbolNode("a.py", "x", kind, 1, "sig")
        assert node.kind == kind


def test_repo_map_edge_frozen() -> None:
    edge = RepoMapEdge("a.py", "b.py", "import")
    with pytest.raises(dataclasses.FrozenInstanceError):
        edge.kind = "call"  # type: ignore[misc]


def test_repo_map_edge_kind_literal() -> None:
    for kind in ("import", "call"):
        edge = RepoMapEdge("a.py", "b.py", kind)
        assert edge.kind == kind


def test_call_ref_frozen() -> None:
    ref = CallRef("a.py", "fn", "bar", 42)
    with pytest.raises(dataclasses.FrozenInstanceError):
        ref.lineno = 0  # type: ignore[misc]


def test_call_ref_fields() -> None:
    ref = CallRef("pkg/a.py", "Cls.method", "helper", 5)
    assert ref.caller_file == "pkg/a.py"
    assert ref.caller_name == "Cls.method"
    assert ref.callee_name == "helper"
    assert ref.lineno == 5
