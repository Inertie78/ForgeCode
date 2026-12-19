# tests/core/repo_map/test_pagerank.py

"""Tests du PageRank maison."""

from __future__ import annotations

import math

from forgecode.core.repo_map.pagerank import pagerank


def test_empty_nodes() -> None:
    assert pagerank([], []) == ()


def test_single_node_no_edge() -> None:
    result = pagerank(["a"], [])
    assert len(result) == 1
    assert result[0][0] == "a"
    assert math.isclose(result[0][1], 1.0)


def test_two_nodes_one_edge() -> None:
    # a → b. b reçoit le score de a, donc b > a.
    result = pagerank(["a", "b"], [("a", "b")])
    scores = dict(result)
    assert scores["b"] > scores["a"]
    assert math.isclose(sum(scores.values()), 1.0, rel_tol=1e-6)


def test_chain() -> None:
    # a → b → c. c devrait être le mieux classé.
    result = pagerank(["a", "b", "c"], [("a", "b"), ("b", "c")])
    scores = dict(result)
    assert scores["c"] > scores["b"] > scores["a"]


def test_cycle_uniform() -> None:
    # a ↔ b. Scores égaux (symétrie).
    result = pagerank(["a", "b"], [("a", "b"), ("b", "a")])
    scores = dict(result)
    assert math.isclose(scores["a"], scores["b"], rel_tol=1e-6)
    assert math.isclose(sum(scores.values()), 1.0, rel_tol=1e-6)


def test_star_center_wins() -> None:
    # a, b, c, d → center. center doit gagner.
    result = pagerank(
        ["a", "b", "c", "d", "center"],
        [("a", "center"), ("b", "center"), ("c", "center"), ("d", "center")],
    )
    scores = dict(result)
    assert scores["center"] == max(scores.values())


def test_self_loop_ignored() -> None:
    # a → a (self-loop) doit être ignoré.
    result = pagerank(["a", "b"], [("a", "a")])
    scores = dict(result)
    # Sans edges effectifs, scores uniformes.
    assert math.isclose(scores["a"], scores["b"], rel_tol=1e-6)


def test_unknown_edge_ignored() -> None:
    # Edge vers nœud inconnu ignoré.
    result = pagerank(["a", "b"], [("a", "x")])
    scores = dict(result)
    assert math.isclose(scores["a"], scores["b"], rel_tol=1e-6)


def test_sum_always_one() -> None:
    nodes = ["a", "b", "c", "d", "e"]
    edges = [("a", "b"), ("b", "c"), ("c", "a"), ("d", "a"), ("e", "b")]
    result = pagerank(nodes, edges)
    total = sum(s for _, s in result)
    assert math.isclose(total, 1.0, rel_tol=1e-6)


def test_deterministic_order() -> None:
    # Deux appels identiques → même résultat (ordre inclus).
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    r1 = pagerank(nodes, edges)
    r2 = pagerank(nodes, edges)
    assert r1 == r2


def test_tie_break_by_name() -> None:
    # Deux nœuds sans arêtes → scores égaux, tri alphabétique.
    result = pagerank(["b", "a"], [])
    names = [n for n, _ in result]
    assert names == ["a", "b"]


def test_damping_zero_uniform() -> None:
    # d=0 → tous les nœuds ont le même score (1/N).
    result = pagerank(
        ["a", "b", "c"],
        [("a", "b"), ("b", "c")],
        damping=0.0,
    )
    scores = dict(result)
    for s in scores.values():
        assert math.isclose(s, 1.0 / 3, rel_tol=1e-6)


def test_duplicate_nodes_deduped() -> None:
    # Nœuds dupliqués dans l'input → dédupliqués.
    result = pagerank(["a", "a", "b"], [("a", "b")])
    names = [n for n, _ in result]
    assert names.count("a") == 1
    assert names.count("b") == 1


def test_max_iter_without_convergence_returns_result() -> None:
    # max_iter=1 → non convergé, mais retourne un résultat valide.
    result = pagerank(
        ["a", "b", "c"],
        [("a", "b"), ("b", "c")],
        max_iter=1,
    )
    assert len(result) == 3
    assert math.isclose(sum(s for _, s in result), 1.0, rel_tol=1e-6)
