# tests/core/test_context_ranking_hybrid.py

"""Tests for core.context.ranking.hybrid."""

from __future__ import annotations

import pytest

from forgecode.core.context.ranking import HybridRanker
from forgecode.core.context.ranking.base import FileRanker
from forgecode.core.context.ranking.config import HybridConfig


# -------------------------------------------------------------------
# Fake rankers for deterministic tests
# -------------------------------------------------------------------


class FakeRanker:
    """A ranker that returns a predefined ordered list.

    The score field of the returned tuples is ignored by HybridRanker
    (which uses only ranks), but we set a plausible value for realism.
    """

    def __init__(self, order: list[str]) -> None:
        self._order = order
        self.calls: list[tuple[list[str], str, str]] = []

    def rank(self, files, root, query):
        self.calls.append((list(files), root, query))
        # Only return files that are in the input, in the
        # predefined order. Score is fake (index-based).
        return [
            (path, float(len(self._order) - i))
            for i, path in enumerate(self._order)
            if path in files
        ]


class FakeReader:
    """Minimal reader for tests that don't actually read."""

    def read(self, path: str) -> str:
        return ""


def make_factory(mapping: dict[str, FakeRanker]):
    """Return a ranker_factory that yields preset FakeRankers."""
    def _factory(strategy: str) -> FileRanker:
        return mapping[strategy]  # type: ignore[return-value]
    return _factory


# -------------------------------------------------------------------
# Contract conformance
# -------------------------------------------------------------------


class TestContract:
    def test_satisfies_file_ranker_protocol(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(strategies=("bm25", "sbert")),
            ranker_factory=make_factory({
                "bm25": FakeRanker([]),
                "sbert": FakeRanker([]),
            }),
        )
        assert isinstance(ranker, FileRanker)

    def test_empty_files_returns_empty_list(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            ranker_factory=make_factory({
                "bm25": FakeRanker([]),
                "sbert": FakeRanker([]),
            }),
        )
        assert ranker.rank([], "/root", "query") == []

    def test_empty_query_returns_empty_list(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            ranker_factory=make_factory({
                "bm25": FakeRanker([]),
                "sbert": FakeRanker([]),
            }),
        )
        assert ranker.rank(["a.py"], "/root", "") == []

    def test_no_ranker_returns_anything_returns_empty(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            ranker_factory=make_factory({
                "bm25": FakeRanker([]),
                "sbert": FakeRanker([]),
            }),
        )
        assert ranker.rank(["a.py"], "/root", "query") == []

    def test_determinism_across_calls(self):
        factory = make_factory({
            "bm25": FakeRanker(["a.py", "b.py"]),
            "sbert": FakeRanker(["b.py", "a.py"]),
        })
        ranker = HybridRanker(
            reader=FakeReader(),
            ranker_factory=factory,
        )
        r1 = ranker.rank(["a.py", "b.py"], "/root", "q")
        r2 = ranker.rank(["a.py", "b.py"], "/root", "q")
        assert r1 == r2


# -------------------------------------------------------------------
# RRF math — hand-checkable cases
# -------------------------------------------------------------------


class TestRRFMath:
    def test_single_strategy_matches_its_own_order(self):
        # With only one strategy, RRF yields a strict order identical
        # to that strategy's order (modulo descending by rank).
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(strategies=("bm25",)),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["a.py", "b.py", "c.py"]),
            }),
        )
        result = ranker.rank(["a.py", "b.py", "c.py"], "/root", "q")
        assert [p for p, _ in result] == ["a.py", "b.py", "c.py"]

    def test_two_strategies_agreeing_reinforce_top_result(self):
        # Both rankers put a.py first, b.py second. RRF should
        # produce the same order, with a.py scoring roughly twice
        # as high as a document appearing only in one strategy.
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(
                strategies=("bm25", "sbert"),
                weights={"bm25": 1.0, "sbert": 1.0},
            ),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["a.py", "b.py"]),
                "sbert": FakeRanker(["a.py", "b.py"]),
            }),
        )
        result = ranker.rank(["a.py", "b.py"], "/root", "q")
        paths = [p for p, _ in result]
        scores = {p: s for p, s in result}
        assert paths == ["a.py", "b.py"]
        # Each doc gets contributions from both rankers.
        assert scores["a.py"] > scores["b.py"]

    def test_two_strategies_disagreeing_merge_by_rank(self):
        # a.py: rank 1 in bm25, rank 2 in sbert
        # b.py: rank 2 in bm25, rank 1 in sbert
        # With equal weights, they should tie exactly and be sorted
        # by path ascending.
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(
                strategies=("bm25", "sbert"),
                weights={"bm25": 1.0, "sbert": 1.0},
            ),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["a.py", "b.py"]),
                "sbert": FakeRanker(["b.py", "a.py"]),
            }),
        )
        result = ranker.rank(["a.py", "b.py"], "/root", "q")
        assert [p for p, _ in result] == ["a.py", "b.py"]
        scores = [s for _, s in result]
        assert scores[0] == pytest.approx(scores[1])

    def test_weighted_rrf_biases_toward_heavier_strategy(self):
        # a.py only in bm25 (rank 1); b.py only in sbert (rank 1).
        # Give bm25 weight 3, sbert weight 1 → a.py should win.
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(
                strategies=("bm25", "sbert"),
                weights={"bm25": 3.0, "sbert": 1.0},
            ),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["a.py"]),
                "sbert": FakeRanker(["b.py"]),
            }),
        )
        result = ranker.rank(["a.py", "b.py"], "/root", "q")
        assert result[0][0] == "a.py"

    def test_file_absent_from_all_rankers_is_excluded(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(strategies=("bm25", "sbert")),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["a.py"]),
                "sbert": FakeRanker(["a.py"]),
            }),
        )
        result = ranker.rank(["a.py", "b.py"], "/root", "q")
        paths = [p for p, _ in result]
        assert "b.py" not in paths
        assert "a.py" in paths

    def test_file_in_only_one_ranker_is_included(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(strategies=("bm25", "sbert")),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["a.py"]),
                "sbert": FakeRanker([]),
            }),
        )
        result = ranker.rank(["a.py"], "/root", "q")
        assert [p for p, _ in result] == ["a.py"]

    def test_scores_are_strictly_positive(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(strategies=("bm25", "sbert")),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["a.py", "b.py"]),
                "sbert": FakeRanker(["b.py", "a.py"]),
            }),
        )
        for _, score in ranker.rank(["a.py", "b.py"], "/root", "q"):
            assert score > 0.0


# -------------------------------------------------------------------
# Config plumbing
# -------------------------------------------------------------------


class TestConfig:
    def test_default_config_uses_bm25_and_sbert(self):
        ranker = HybridRanker(
            reader=FakeReader(),
            ranker_factory=make_factory({
                "bm25": FakeRanker([]),
                "sbert": FakeRanker([]),
            }),
        )
        assert ranker.config.strategies == ("bm25", "sbert")

    def test_strategies_are_called_in_order(self):
        order_seen: list[str] = []

        class OrderTrackingRanker:
            def __init__(self, name: str) -> None:
                self._name = name
            def rank(self, files, root, query):  # noqa: ARG002
                order_seen.append(self._name)
                return []

        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(strategies=("lexical", "bm25", "sbert")),
            ranker_factory=lambda s: OrderTrackingRanker(s),  # type: ignore[arg-type]
        )
        ranker.rank(["a.py"], "/root", "q")
        assert order_seen == ["lexical", "bm25", "sbert"]

    def test_weights_from_config_are_honored(self):
        # Use a single doc that appears only in the "heavy" strategy
        # vs one that appears only in the "light" strategy.
        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(
                strategies=("bm25", "sbert"),
                weights={"bm25": 10.0, "sbert": 1.0},
            ),
            ranker_factory=make_factory({
                "bm25": FakeRanker(["heavy.py"]),
                "sbert": FakeRanker(["light.py"]),
            }),
        )
        result = ranker.rank(["heavy.py", "light.py"], "/root", "q")
        assert result[0][0] == "heavy.py"


# -------------------------------------------------------------------
# Error propagation (D-HYBRID-3)
# -------------------------------------------------------------------


class TestErrorPropagation:
    def test_ranker_exception_propagates(self):
        class BoomRanker:
            def rank(self, files, root, query):  # noqa: ARG002
                raise RuntimeError("boom")

        ranker = HybridRanker(
            reader=FakeReader(),
            config=HybridConfig(strategies=("bm25",)),
            ranker_factory=lambda s: BoomRanker(),  # type: ignore[arg-type]
        )
        with pytest.raises(RuntimeError, match="boom"):
            ranker.rank(["a.py"], "/root", "q")

    def test_factory_exception_propagates(self):
        def failing_factory(strategy: str):  # noqa: ARG001
            raise ImportError("simulated missing dependency")

        with pytest.raises(ImportError, match="simulated"):
            HybridRanker(
                reader=FakeReader(),
                config=HybridConfig(strategies=("bm25",)),
                ranker_factory=failing_factory,
            )
