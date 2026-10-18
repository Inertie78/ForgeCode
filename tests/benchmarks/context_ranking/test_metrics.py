# tests/benchmarks/context_ranking/test_metrics.py

"""Tests for core.context.benchmarks.ranking.metrics."""

from __future__ import annotations

import pytest

from forgecode.benchmarks.context_ranking.metrics import(
    Metrics,
    aggregate_metrics,
    hit_at_k,
    ndcg_at_k,
    reciprocal_rank,
)


# ---------------------------------------------------------------------------
# hit_at_k
# ---------------------------------------------------------------------------


class TestHitAtK:
    def test_present_at_position_1(self):
        assert hit_at_k("a", ["a", "b", "c"], 1) == 1.0

    def test_present_at_position_2(self):
        assert hit_at_k("a", ["b", "a", "c"], 1) == 0.0
        assert hit_at_k("a", ["b", "a", "c"], 2) == 1.0

    def test_present_at_position_3(self):
        assert hit_at_k("a", ["b", "c", "a"], 2) == 0.0
        assert hit_at_k("a", ["b", "c", "a"], 3) == 1.0

    def test_absent(self):
        assert hit_at_k("a", ["b", "c"], 10) == 0.0

    def test_empty_ranked(self):
        assert hit_at_k("a", [], 1) == 0.0

    def test_invalid_k(self):
        with pytest.raises(ValueError):
            hit_at_k("a", ["a"], 0)
        with pytest.raises(ValueError):
            hit_at_k("a", ["a"], -1)


# ---------------------------------------------------------------------------
# reciprocal_rank
# ---------------------------------------------------------------------------


class TestReciprocalRank:
    def test_position_1(self):
        assert reciprocal_rank("a", ["a", "b"]) == 1.0

    def test_position_2(self):
        assert reciprocal_rank("a", ["b", "a"]) == 0.5

    def test_position_3(self):
        assert reciprocal_rank("a", ["b", "c", "a"]) == pytest.approx(1 / 3)

    def test_absent(self):
        assert reciprocal_rank("a", ["b", "c"]) == 0.0

    def test_empty(self):
        assert reciprocal_rank("a", []) == 0.0


# ---------------------------------------------------------------------------
# ndcg_at_k
# ---------------------------------------------------------------------------


class TestNDCGAtK:
    def test_position_1(self):
        # DCG = 1 / log2(2) = 1.0, IDCG = 1.0, nDCG = 1.0
        assert ndcg_at_k("a", ["a", "b"], 10) == pytest.approx(1.0)

    def test_position_2(self):
        # DCG = 1 / log2(3) ≈ 0.6309, IDCG = 1.0
        expected = 1.0 / 1.584962500721156
        assert ndcg_at_k("a", ["b", "a"], 10) == pytest.approx(expected, rel=1e-6)

    def test_absent(self):
        assert ndcg_at_k("a", ["b", "c"], 10) == 0.0

    def test_beyond_k(self):
        # 'a' is at position 5, but k=3 → absent from top-k
        assert ndcg_at_k("a", ["b", "c", "d", "e", "a"], 3) == 0.0

    def test_invalid_k(self):
        with pytest.raises(ValueError):
            ndcg_at_k("a", ["a"], 0)


# ---------------------------------------------------------------------------
# aggregate_metrics
# ---------------------------------------------------------------------------


class TestAggregateMetrics:
    def test_empty_input(self):
        m = aggregate_metrics([])
        assert isinstance(m, Metrics)
        assert m.n_queries == 0
        assert m.hit_at_1 == 0.0
        assert m.mrr == 0.0

    def test_single_perfect_query(self):
        m = aggregate_metrics([("a", ["a"])])
        assert m.hit_at_1 == 1.0
        assert m.hit_at_3 == 1.0
        assert m.hit_at_5 == 1.0
        assert m.mrr == 1.0
        assert m.ndcg_at_10 == pytest.approx(1.0)
        assert m.n_queries == 1

    def test_single_absent_query(self):
        m = aggregate_metrics([("a", ["b"])])
        assert m.hit_at_1 == 0.0
        assert m.hit_at_3 == 0.0
        assert m.hit_at_5 == 0.0
        assert m.mrr == 0.0
        assert m.ndcg_at_10 == 0.0

    def test_mixed_queries(self):
        # Query 1: 'a' is rank 1 → perfect
        # Query 2: 'a' is rank 3 → hit@3 yes, hit@1 no, mrr=1/3
        per_query = [
            ("a", ["a", "b", "c"]),
            ("a", ["b", "c", "a"]),
        ]
        m = aggregate_metrics(per_query)
        assert m.hit_at_1 == 0.5
        assert m.hit_at_3 == 1.0
        assert m.hit_at_5 == 1.0
        assert m.mrr == pytest.approx((1.0 + 1 / 3) / 2)
        assert m.n_queries == 2

    def test_all_absent(self):
        per_query = [
            ("a", ["b", "c"]),
            ("d", ["e", "f"]),
        ]
        m = aggregate_metrics(per_query)
        assert m.hit_at_1 == 0.0
        assert m.hit_at_3 == 0.0
        assert m.mrr == 0.0

    def test_as_dict_rounds(self):
        m = aggregate_metrics([("a", ["a"])])
        d = m.as_dict()
        assert d["hit@1"] == 1.0
        assert d["mrr"] == 1.0
        assert d["n_queries"] == 1
        assert "ndcg@10" in d
