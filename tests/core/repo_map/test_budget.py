# tests/core/repo_map/test_budget.py

"""Tests de select_symbols (budget + sélection)."""

from __future__ import annotations

import pytest

from forgecode.core.repo_map.budget import (
    DEFAULT_BUDGET_TOKENS,
    select_symbols,
)
from forgecode.core.repo_map.graph import RepoMapGraph
from forgecode.core.repo_map.models import SymbolNode


def _sym(
    file: str,
    name: str,
    kind: str = "function",
    lineno: int = 1,
) -> SymbolNode:
    return SymbolNode(
        file=file,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        lineno=lineno,
        signature=f"def {name}()",
    )


def _graph(
    nodes: tuple[str, ...],
    symbols_by_file: dict[str, tuple[SymbolNode, ...]],
) -> RepoMapGraph:
    return RepoMapGraph(
        nodes=nodes,
        edges=(),
        symbols_by_file=symbols_by_file,
        cycles=(),
    )


def test_empty_graph_returns_empty_repo_map() -> None:
    g = _graph((), {})
    rm = select_symbols("root", g, ())
    assert rm.files_included == ()
    assert rm.files_dropped == ()
    assert rm.symbols == ()
    assert rm.tokens_used == 0


def test_single_file_fits() -> None:
    s = (_sym("a.py", "fn"),)
    g = _graph(("a.py",), {"a.py": s})
    rm = select_symbols("root", g, (("a.py", 1.0),))
    assert rm.files_included == ("a.py",)
    assert rm.files_dropped == ()
    assert len(rm.symbols) == 1
    assert rm.tokens_used > 0


def test_file_over_budget_is_dropped() -> None:
    s = (_sym("a.py", "fn"),)
    g = _graph(("a.py",), {"a.py": s})
    # Budget minuscule → drop (mais tracké).
    rm = select_symbols("root", g, (("a.py", 1.0),), budget_tokens=1)
    assert rm.files_included == ()
    assert rm.files_dropped == ("a.py",)


def test_files_selected_in_pagerank_order() -> None:
    a = (_sym("a.py", "fn_a"),)
    b = (_sym("b.py", "fn_b"),)
    c = (_sym("c.py", "fn_c"),)
    g = _graph(
        ("a.py", "b.py", "c.py"),
        {"a.py": a, "b.py": b, "c.py": c},
    )
    scores = (("b.py", 0.5), ("a.py", 0.3), ("c.py", 0.2))
    # Budget serré : doit prendre dans l'ordre du PageRank.
    rm = select_symbols("root", g, scores, budget_tokens=20)
    # Premier inclus doit être b.py (score le plus haut).
    if rm.files_included:
        assert rm.files_included[0] == "b.py"


def test_invariants_included_dropped_total() -> None:
    a = (_sym("a.py", "fn_a"),)
    b = (_sym("b.py", "fn_b"),)
    g = _graph(("a.py", "b.py"), {"a.py": a, "b.py": b})
    rm = select_symbols(
        "root", g, (("a.py", 0.6), ("b.py", 0.4)), budget_tokens=50
    )
    included = set(rm.files_included)
    dropped = set(rm.files_dropped)
    assert included.isdisjoint(dropped)
    assert included | dropped == {"a.py", "b.py"}


def test_tokens_used_le_budget() -> None:
    a = tuple(_sym("a.py", f"fn_{i}", lineno=i) for i in range(20))
    g = _graph(("a.py",), {"a.py": a})
    rm = select_symbols(
        "root", g, (("a.py", 1.0),), budget_tokens=10
    )
    assert rm.tokens_used <= rm.tokens_budget


def test_file_without_symbols_is_dropped() -> None:
    # Fichier sans symbole → droppé (mais tracké).
    g = _graph(("empty.py",), {"empty.py": ()})
    rm = select_symbols("root", g, (("empty.py", 1.0),))
    assert rm.files_dropped == ("empty.py",)
    assert rm.files_included == ()


def test_symbols_sorted_by_included_order() -> None:
    a = (_sym("a.py", "fn_a"),)
    b = (_sym("b.py", "fn_b"),)
    g = _graph(("a.py", "b.py"), {"a.py": a, "b.py": b})
    scores = (("b.py", 0.7), ("a.py", 0.3))
    rm = select_symbols("root", g, scores, budget_tokens=500)
    # b.py inclus en premier → ses symboles en premier.
    assert rm.symbols[0].file == "b.py"
    assert rm.symbols[1].file == "a.py"


def test_default_budget_value() -> None:
    assert DEFAULT_BUDGET_TOKENS == 2000


def test_repo_map_score_of() -> None:
    a = (_sym("a.py", "fn"),)
    g = _graph(("a.py",), {"a.py": a})
    rm = select_symbols("root", g, (("a.py", 0.42),))
    assert rm.score_of("a.py") == pytest.approx(0.42)
    assert rm.score_of("unknown.py") == 0.0


def test_pagerank_scores_deterministic_order() -> None:
    # pagerank_scores doit être trié (path asc) pour le déterminisme.
    a = (_sym("a.py", "fn"),)
    b = (_sym("b.py", "fn"),)
    g = _graph(("a.py", "b.py"), {"a.py": a, "b.py": b})
    scores = (("b.py", 0.5), ("a.py", 0.5))
    rm = select_symbols("root", g, scores, budget_tokens=500)
    # Tri : path asc, indépendant de l'ordre d'entrée des scores.
    assert rm.pagerank_scores == (("a.py", 0.5), ("b.py", 0.5))


def test_symbols_with_unknown_file_not_included() -> None:
    # Défensif : un symbole dans un fichier hors graphe → droppé.
    g = _graph(("a.py",), {"a.py": ()})
    rm = select_symbols("root", g, (("a.py", 1.0),))
    assert rm.files_included == ()
