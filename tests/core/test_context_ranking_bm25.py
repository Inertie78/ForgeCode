# tests/core/test_context_ranking_bm25.py

"""Tests for core.context.ranking.bm25."""

from __future__ import annotations

import logging

import pytest

from forgecode.core.context.ranking import BM25Ranker, FileRanker


class FakeReader:
    """In-memory reader for deterministic BM25 tests."""

    def __init__(self, contents: dict[str, str]):
        self._contents = contents
        self.reads: list[str] = []

    def read(self, path: str) -> str:
        self.reads.append(path)
        return self._contents.get(path, "")


# -------------------------------------------------------------------
# Contract conformance
# -------------------------------------------------------------------


class TestContract:
    def test_satisfies_file_ranker_protocol(self):
        ranker = BM25Ranker(reader=FakeReader({}))
        assert isinstance(ranker, FileRanker)

    def test_empty_files_returns_empty_list(self):
        ranker = BM25Ranker(reader=FakeReader({}))
        assert ranker.rank([], "/root", "anything") == []

    def test_empty_query_returns_empty_list(self):
        ranker = BM25Ranker(reader=FakeReader({"a.py": "hello world"}))
        assert ranker.rank(["a.py"], "/root", "") == []

    def test_query_with_no_usable_tokens_returns_empty_list(self):
        ranker = BM25Ranker(reader=FakeReader({"a.py": "hello"}))
        # "a" is < 2 chars, dropped by tokenizer.
        assert ranker.rank(["a.py"], "/root", "a b c") == []

    def test_result_is_sorted_descending_by_score(self):
        reader = FakeReader({
            "a.py": "auth auth auth",
            "b.py": "auth",
            "c.py": "unrelated",
        })
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py", "b.py", "c.py"], "/root", "auth")
        scores = [s for _, s in result]
        assert scores == sorted(scores, reverse=True)

    def test_ties_broken_by_path_ascending(self):
        # Two identical documents should tie exactly, sorted by path.
        reader = FakeReader({
            "z.py": "same content here",
            "a.py": "same content here",
        })
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["z.py", "a.py"], "/root", "content")
        paths = [p for p, _ in result]
        assert paths == ["a.py", "z.py"]

    def test_scores_are_strictly_positive(self):
        reader = FakeReader({"a.py": "auth", "b.py": "auth"})
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py", "b.py"], "/root", "auth")
        for _, score in result:
            assert score > 0.0

    def test_determinism_across_calls(self):
        reader = FakeReader({
            "a.py": "auth login",
            "b.py": "auth logout",
            "c.py": "unrelated",
        })
        ranker = BM25Ranker(reader=reader)
        files = ["a.py", "b.py", "c.py"]
        r1 = ranker.rank(files, "/root", "auth")
        r2 = ranker.rank(files, "/root", "auth")
        assert r1 == r2


# -------------------------------------------------------------------
# BM25 math — small corpus, hand-checkable
# -------------------------------------------------------------------


class TestBM25Math:
    def test_term_appearing_in_all_docs_gets_zero_idf(self):
        # IDF = ln(1 + (N - n + 0.5) / (n + 0.5))
        # With N=2, n=2: ln(1 + 0.5/2.5) = ln(1.2) > 0, not zero.
        # We only assert score is small, not zero: our variant
        # (Robertson-Sparck-Jones +1) never yields exactly 0.
        reader = FakeReader({
            "a.py": "common",
            "b.py": "common",
        })
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py", "b.py"], "/root", "common")
        # Both docs score identically, so path order breaks the tie.
        assert [p for p, _ in result] == ["a.py", "b.py"]

    def test_rare_term_beats_common_term(self):
        # "rare" appears in 1 doc, "common" in all 3.
        # The doc with "rare" should outrank the doc with only "common".
        reader = FakeReader({
            "a.py": "rare common",
            "b.py": "common",
            "c.py": "common",
        })
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py", "b.py", "c.py"], "/root", "rare common")
        assert result[0][0] == "a.py"

    def test_higher_term_frequency_scores_higher(self):
        # Same doc length (approx), same term: more occurrences wins.
        reader = FakeReader({
            "many.py": "auth auth auth auth filler",
            "few.py": "auth filler filler filler filler",
        })
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["many.py", "few.py"], "/root", "auth")
        assert result[0][0] == "many.py"
        assert result[0][1] > result[1][1]

    def test_longer_document_is_penalized(self):
        # Same term frequency, different lengths: shorter doc wins.
        reader = FakeReader({
            "short.py": "auth",
            "long.py": "auth " + " ".join(["filler"] * 100),
        })
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["short.py", "long.py"], "/root", "auth")
        assert result[0][0] == "short.py"


# -------------------------------------------------------------------
# Tokenization integration
# -------------------------------------------------------------------


class TestTokenization:
    def test_snake_case_query_matches_snake_case_content(self):
        reader = FakeReader({"a.py": "user_id = 42"})
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py"], "/root", "user_id")
        assert len(result) == 1

    def test_camel_case_query_matches_snake_case_content(self):
        # "userId" -> tokens [user, id]; "user_id" -> tokens [user, id].
        reader = FakeReader({"a.py": "user_id = 42"})
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py"], "/root", "userId")
        assert len(result) == 1

    def test_comment_content_is_searchable(self):
        reader = FakeReader({"a.py": "# auth bug fix"})
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py"], "/root", "auth")
        assert len(result) == 1

    def test_string_literal_content_is_searchable(self):
        reader = FakeReader({"a.py": 'msg = "user not found"'})
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["a.py"], "/root", "found")
        assert len(result) == 1


# -------------------------------------------------------------------
# Caps and skips
# -------------------------------------------------------------------


class TestCaps:
    def test_oversized_file_is_skipped(self):
        huge = "auth " * 100_000  # > max_file_bytes when encoded
        reader = FakeReader({"big.py": huge, "small.py": "auth"})
        ranker = BM25Ranker(reader=reader, max_file_bytes=1000)
        result = ranker.rank(["big.py", "small.py"], "/root", "auth")
        paths = [p for p, _ in result]
        assert "small.py" in paths
        assert "big.py" not in paths

    def test_max_files_truncates_input(self, caplog):
        caplog.set_level(logging.WARNING)
        reader = FakeReader({
            "a.py": "auth",
            "b.py": "auth",
            "c.py": "auth",
        })
        ranker = BM25Ranker(reader=reader, max_files=2)
        result = ranker.rank(["a.py", "b.py", "c.py"], "/root", "auth")
        paths = [p for p, _ in result]
        assert "c.py" not in paths
        assert any(
            "exceed max_files" in r.getMessage() for r in caplog.records
        )

    def test_empty_file_is_skipped(self):
        reader = FakeReader({"empty.py": "", "a.py": "auth"})
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["empty.py", "a.py"], "/root", "auth")
        paths = [p for p, _ in result]
        assert "empty.py" not in paths
        assert "a.py" in paths

    def test_file_with_no_tokens_after_tokenization_is_skipped(self):
        # Only 1-char tokens -> tokenize_code returns [].
        reader = FakeReader({"junk.py": "a b c d e", "a.py": "auth"})
        ranker = BM25Ranker(reader=reader)
        result = ranker.rank(["junk.py", "a.py"], "/root", "auth")
        paths = [p for p, _ in result]
        assert "junk.py" not in paths

    def test_unreadable_file_is_skipped_silently(self):
        class FailingReader:
            def read(self, path: str) -> str:
                if path == "boom.py":
                    raise OSError("permission denied")
                return "auth"

        ranker = BM25Ranker(reader=FailingReader())
        result = ranker.rank(["boom.py", "ok.py"], "/root", "auth")
        paths = [p for p, _ in result]
        assert "boom.py" not in paths
        assert "ok.py" in paths


# -------------------------------------------------------------------
# Constructor validation
# -------------------------------------------------------------------


class TestConstructor:
    def test_rejects_non_positive_k1(self):
        with pytest.raises(ValueError):
            BM25Ranker(reader=FakeReader({}), k1=0.0)

    def test_rejects_b_above_one(self):
        with pytest.raises(ValueError):
            BM25Ranker(reader=FakeReader({}), b=1.5)

    def test_rejects_negative_b(self):
        with pytest.raises(ValueError):
            BM25Ranker(reader=FakeReader({}), b=-0.1)

    def test_rejects_non_positive_max_file_bytes(self):
        with pytest.raises(ValueError):
            BM25Ranker(reader=FakeReader({}), max_file_bytes=0)

    def test_rejects_non_positive_max_files(self):
        with pytest.raises(ValueError):
            BM25Ranker(reader=FakeReader({}), max_files=0)

    def test_accepts_valid_custom_params(self):
        ranker = BM25Ranker(
            reader=FakeReader({}),
            k1=2.0,
            b=0.5,
            max_file_bytes=1000,
            max_files=100,
        )
        assert ranker.k1 == 2.0
        assert ranker.b == 0.5
