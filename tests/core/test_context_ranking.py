# tests/core/test_context_ranking.py

"""Tests for core.context.ranking (base, lexical, factory)."""

from __future__ import annotations

import pytest

from forgecode.core.context.file_scorer import FileScorer
from forgecode.core.context.ranking import (
    BM25Ranker,
    FileRanker,
    HybridRanker,
    LexicalRanker,
    build_ranker,
)
from forgecode.core.context.ranking.base import FileRanker as FileRankerFromBase

# -------------------------------------------------------------------
# Protocol conformance
# -------------------------------------------------------------------


class TestFileRankerProtocol:
    def test_protocol_is_importable_from_package(self):
        # Public API exports it, and it's the same object as in base.py.
        assert FileRanker is FileRankerFromBase

    def test_lexical_ranker_satisfies_protocol(self):
        # Structural typing: no inheritance required.
        ranker = LexicalRanker()
        assert isinstance(ranker, FileRanker)

    def test_conforming_duck_type_satisfies_protocol(self):
        class DuckRanker:
            def rank(self, files, root, query):  # noqa: ARG002
                return []

        assert isinstance(DuckRanker(), FileRanker)

    def test_non_conforming_class_fails_protocol(self):
        class NotARanker:
            def score(self, files, root, query):  # noqa: ARG002
                return []

        assert not isinstance(NotARanker(), FileRanker)

    def test_object_without_rank_fails_protocol(self):
        assert not isinstance(object(), FileRanker)


# -------------------------------------------------------------------
# LexicalRanker
# -------------------------------------------------------------------


class TestLexicalRanker:
    def test_empty_files_returns_empty_list(self):
        ranker = LexicalRanker()
        assert ranker.rank([], "/root", "anything") == []

    def test_extension_and_depth_bonuses_apply_even_without_match(self):
        # FileScorer gives structural bonuses (extension, depth) that
        # do NOT depend on the query. A .py file at depth 0 gets
        # +1.0 (CODE_EXT) +0.6 (depth=0) = 1.6 even when the query
        # matches nothing. This is deliberate: lexical ranking favors
        # plausible context over empty context.
        ranker = LexicalRanker()
        result = ranker.rank(["a.py", "b.py"], "/root", "zzzzz")
        assert [path for path, _ in result] == ["a.py", "b.py"]
        assert all(score > 0.0 for _, score in result)

    def test_empty_result_only_when_no_structural_bonus(self):
        # A file with an unknown extension at deep depth gets no
        # bonus and no query match → excluded entirely.
        ranker = LexicalRanker()
        # .xyz is not in CODE_EXT / CONFIG_EXT / DOC_EXT
        # Path has 2 separators → depth=2 → bonus = max(0, 2-2)*0.3 = 0
        result = ranker.rank(
            ["some/deep/path/file.xyz"],
            "/root",
            "zzzzz",
        )
        assert result == []

    def test_matching_file_is_returned(self):
        ranker = LexicalRanker()
        result = ranker.rank(["auth.py", "utils.py"], "/root", "auth")
        paths = [path for path, _ in result]
        assert "auth.py" in paths

    def test_result_is_sorted_descending_by_score(self):
        ranker = LexicalRanker()
        result = ranker.rank(
            ["auth.py", "auth_handler.py", "other.py"],
            "/root",
            "auth",
        )
        scores = [score for _, score in result]
        assert scores == sorted(scores, reverse=True)

    def test_ties_broken_by_path_ascending(self):
        # Force two files with identical scores by using the same
        # basename length and no filename match for the query.
        ranker = LexicalRanker()
        result = ranker.rank(
            ["z.py", "a.py", "m.py"],
            "/root",
            "unmatchable_query",
        )
        # All these should get the same extension bonus (0.0? .py is
        # CODE_EXT so +1.0), no keyword match, depth 0 → +0.6.
        # Wait — they need score > 0 to be included. With empty
        # match they still get extension + depth bonuses.
        # So all are included with identical scores.
        paths = [path for path, _ in result]
        assert paths == sorted(paths)

    def test_scores_are_strictly_positive(self):
        ranker = LexicalRanker()
        result = ranker.rank(["a.py", "b.py"], "/root", "a")
        for _, score in result:
            assert score > 0.0

    def test_determinism_across_calls(self):
        ranker = LexicalRanker()
        files = ["auth.py", "auth_handler.py", "utils.py", "main.py"]
        r1 = ranker.rank(files, "/root", "auth")
        r2 = ranker.rank(files, "/root", "auth")
        assert r1 == r2

    def test_accepts_injected_scorer(self):
        # A custom scorer with predictable behavior lets us verify
        # that LexicalRanker delegates to it and only normalizes
        # the output order.
        class RecordingScorer(FileScorer):
            def __init__(self):
                self.calls = []

            def score(self, files, root, query):
                self.calls.append((list(files), root, query))
                # Return unsorted, and include a negative score
                # to verify filtering.
                return [("b.py", 1.0), ("a.py", 3.0), ("c.py", -1.0)]

        scorer = RecordingScorer()
        ranker = LexicalRanker(scorer=scorer)
        result = ranker.rank(["x"], "/root", "q")

        assert scorer.calls == [(["x"], "/root", "q")]
        # Sorted desc by score; negative excluded.
        assert result == [("a.py", 3.0), ("b.py", 1.0)]

    def test_default_scorer_used_when_none_injected(self):
        ranker = LexicalRanker()
        # No way to inspect the private scorer, but the ranker must
        # not crash. Smoke test.
        assert isinstance(ranker.rank(["a.py"], "/root", "a"), list)


# -------------------------------------------------------------------
# Factory
# -------------------------------------------------------------------


class TestBuildRanker:
    def test_lexical_returns_lexical_ranker(self):
        ranker = build_ranker("lexical")
        assert isinstance(ranker, LexicalRanker)

    def test_lexical_satisfies_protocol(self):
        ranker = build_ranker("lexical")
        assert isinstance(ranker, FileRanker)

    def test_each_call_returns_fresh_instance(self):
        r1 = build_ranker("lexical")
        r2 = build_ranker("lexical")
        assert r1 is not r2

    def test_hybrid_requires_reader(self):
        # 'hybrid' is implemented, but requires a reader (for its
        # content-based sub-rankers).
        with pytest.raises(ValueError, match="reader"):
            build_ranker("hybrid")

    def test_sbert_requires_reader(self):
        # 'sbert' is implemented, but requires a reader (and a
        # summarizer) at construction.
        with pytest.raises(ValueError, match="reader"):
            build_ranker("sbert")

    def test_unknown_strategy_raises_value_error(self):
        with pytest.raises(ValueError):
            build_ranker("magic")  # type: ignore[arg-type]

    def test_bm25_without_reader_raises_value_error(self):
        with pytest.raises(ValueError, match="reader"):
            build_ranker("bm25")

    def test_bm25_with_reader_returns_bm25_ranker(self):
        class FakeReader:
            def read(self, path: str) -> str:
                return ""

        ranker = build_ranker("bm25", reader=FakeReader())
        assert isinstance(ranker, BM25Ranker)

    def test_bm25_satisfies_protocol(self):
        class FakeReader:
            def read(self, path: str) -> str:
                return ""

        ranker = build_ranker("bm25", reader=FakeReader())
        assert isinstance(ranker, FileRanker)

    def test_hybrid_with_reader_returns_hybrid_ranker(self):
        class FakeReader:
            def read(self, path: str) -> str:
                return ""

        class FakeSummarizer:
            def summarize(self, path, content):
                from forgecode.core.context.summarizer import ContextSummary
                return ContextSummary(path=path)

        ranker = build_ranker(
            "hybrid",
            reader=FakeReader(),
            summarizer=FakeSummarizer(),  # type: ignore[arg-type]
        )
        assert isinstance(ranker, HybridRanker)

    def test_hybrid_satisfies_protocol(self):
        class FakeReader:
            def read(self, path: str) -> str:
                return ""

        class FakeSummarizer:
            def summarize(self, path, content):
                from forgecode.core.context.summarizer import ContextSummary
                return ContextSummary(path=path)

        ranker = build_ranker(
            "hybrid",
            reader=FakeReader(),
            summarizer=FakeSummarizer(),  # type: ignore[arg-type]
        )
        assert isinstance(ranker, FileRanker)
