# tests/core/test_context_builder_bundle.py

"""Tests for ContextBundle and ContextBuilder.build_bundle."""

import json
import logging

import pytest

from forgecode.core.context.context_builder import (
    ContextBuilder,
    ContextBundle,
    ContextFile,
)
from forgecode.core.context.tokenizer import HeuristicEstimator
from forgecode.core.context.summarizer import ContextSummarizer

class FakeReader:
    """In-memory reader for deterministic tests."""

    def __init__(self, contents: dict[str, str]):
        self._contents = contents
        self.reads: list[str] = []

    def read(self, path: str) -> str:
        self.reads.append(path)
        return self._contents.get(path, "")


# -------------------------------------------------------------------
# Compatibility: build() must still work
# -------------------------------------------------------------------


class TestBuildCompat:
    def test_build_returns_list_of_context_files(self):
        reader = FakeReader({"a.py": "hello world"})
        builder = ContextBuilder(max_tokens=1000)
        result = builder.build([("a.py", 3.0)], reader)

        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], ContextFile)
        assert result[0].path == "a.py"
        assert result[0].score == 3.0
        assert result[0].content == "hello world"

    def test_build_with_small_budget_drops_everything(self):
        reader = FakeReader({"a.py": "x " * 1000})
        builder = ContextBuilder(max_tokens=10)
        result = builder.build([("a.py", 3.0)], reader)
        assert not result

    def test_build_ignores_empty_files(self):
        reader = FakeReader({"a.py": "   \n\n", "b.py": "hello"})
        builder = ContextBuilder(max_tokens=1000)
        result = builder.build([("a.py", 3.0), ("b.py", 2.0)], reader)
        assert [f.path for f in result] == ["b.py"]


# -------------------------------------------------------------------
# build_bundle: new API with manifest
# -------------------------------------------------------------------


class TestBuildBundle:
    def test_returns_context_bundle(self):
        reader = FakeReader({"a.py": "hello"})
        builder = ContextBuilder(max_tokens=1000)
        bundle = builder.build_bundle([("a.py", 3.0)], reader)

        assert isinstance(bundle, ContextBundle)
        assert bundle.query == ""

    def test_query_is_stored(self):
        reader = FakeReader({"a.py": "hello"})
        builder = ContextBuilder(max_tokens=1000)
        bundle = builder.build_bundle([("a.py", 3.0)], reader, query="test query")
        assert bundle.query == "test query"

    def test_included_contains_paths_in_files(self):
        reader = FakeReader({"a.py": "hello", "b.py": "world"})
        builder = ContextBuilder(max_tokens=1000)
        bundle = builder.build_bundle(
            [("a.py", 3.0), ("b.py", 2.0)], reader
        )
        assert set(bundle.included) == {"a.py", "b.py"}
        assert {f.path for f in bundle.files} == set(bundle.included)

    def test_dropped_contains_oversized_paths(self):
        reader = FakeReader({
            "small.py": "hello",
            "big.py": "x " * 10000,
        })
        builder = ContextBuilder(max_tokens=100)
        bundle = builder.build_bundle(
            [("small.py", 3.0), ("big.py", 2.0)], reader
        )
        assert "small.py" in bundle.included
        assert "big.py" in bundle.dropped

    def test_manifest_is_disjoint(self):
        reader = FakeReader({
            "a.py": "hello",
            "b.py": "x " * 10000,
            "c.py": "   ",  # empty → not in any list
        })
        builder = ContextBuilder(max_tokens=100)
        bundle = builder.build_bundle(
            [("a.py", 3.0), ("b.py", 2.0), ("c.py", 1.0)], reader
        )
        inc = set(bundle.included)
        drop = set(bundle.dropped)
        summ = set(bundle.summarized)
        assert inc.isdisjoint(drop)
        assert inc.isdisjoint(summ)
        assert drop.isdisjoint(summ)

    def test_manifest_covers_all_non_empty_paths(self):
        # Invariant fort : chaque fichier non-vide finit dans exactement
        # un des 3 ensembles. Les fichiers vides sont absents partout.
        reader = FakeReader({
            "a.py": "hello",
            "b.py": "x " * 10000,
            "c.py": "   ",  # vide
        })
        builder = ContextBuilder(max_tokens=100)
        bundle = builder.build_bundle(
            [("a.py", 3.0), ("b.py", 2.0), ("c.py", 1.0)], reader
        )
        covered = set(bundle.included) | set(bundle.dropped) | set(bundle.summarized)
        assert covered == {"a.py", "b.py"}
        assert "c.py" not in covered

    @pytest.mark.parametrize("budget", [50, 100, 500, 1000, 4096])
    def test_never_exceeds_budget(self, budget):
        # Invariant fondamental, testé sur plusieurs budgets
        reader = FakeReader({
            f"f{i}.py": "word " * 100 for i in range(10)
        })
        builder = ContextBuilder(max_tokens=budget)
        bundle = builder.build_bundle(
            [(f"f{i}.py", 1.0) for i in range(10)], reader
        )
        assert bundle.tokens_used <= bundle.tokens_budget

    def test_determinism(self):
        reader = FakeReader({"a.py": "hello", "b.py": "world"})
        builder = ContextBuilder(max_tokens=1000)
        scored = [("a.py", 3.0), ("b.py", 2.0)]
        b1 = builder.build_bundle(scored, reader)
        b2 = builder.build_bundle(scored, reader)
        assert b1.included == b2.included
        assert b1.tokens_used == b2.tokens_used

    def test_to_dict_is_json_compatible(self):
        reader = FakeReader({"a.py": "hello"})
        builder = ContextBuilder(max_tokens=1000)
        bundle = builder.build_bundle([("a.py", 3.0)], reader, query="q")
        d = bundle.to_dict()
        # Doit être sérialisable sans erreur
        json.dumps(d)
        assert d["query"] == "q"
        assert d["files_included"] == ["a.py"]
        assert d["num_files"] == 1


class TestEmptyFilesHandling:
    def test_empty_files_not_in_manifest(self):
        reader = FakeReader({"a.py": "   \n\n", "b.py": "hello"})
        builder = ContextBuilder(max_tokens=1000)
        bundle = builder.build_bundle([("a.py", 3.0), ("b.py", 2.0)], reader)
        assert "a.py" not in bundle.included
        assert "a.py" not in bundle.dropped
        assert "a.py" not in bundle.summarized


class TestCustomEstimator:
    def test_custom_estimator_is_used(self):
        class FixedEstimator:
            def __init__(self):
                self.calls = 0
                self.value = 5

            def estimate(self, text: str) -> int:
                self.calls += 1
                return self.value

        est = FixedEstimator()
        reader = FakeReader({"a.py": "hello"})
        builder = ContextBuilder(max_tokens=1000, estimator=est)
        bundle = builder.build_bundle([("a.py", 3.0)], reader)
        assert est.calls == 1
        assert bundle.tokens_used == 5

    def test_custom_estimator_not_called_for_empty_files(self):
        class CountingEstimator:
            def __init__(self):
                self.calls = 0

            def estimate(self, text: str) -> int:
                self.calls += 1
                return 5

        est = CountingEstimator()
        reader = FakeReader({"a.py": "   ", "b.py": "hello"})
        builder = ContextBuilder(max_tokens=1000, estimator=est)
        builder.build_bundle([("a.py", 3.0), ("b.py", 2.0)], reader)
        # Seul b.py passe le filtre strip() → 1 seul appel
        assert est.calls == 1

    def test_heuristic_estimator_is_default(self):
        builder = ContextBuilder(max_tokens=1000)
        assert isinstance(builder.estimator, HeuristicEstimator)


class TestLogging:
    def test_build_logs_at_debug_level(self, caplog):
        caplog.set_level(logging.DEBUG)
        reader = FakeReader({"a.py": "hello"})
        builder = ContextBuilder(max_tokens=1000)
        builder.build_bundle([("a.py", 3.0)], reader)
        assert any(
            "Context built" in record.getMessage()
            for record in caplog.records
        )

# -------------------------------------------------------------------
# Summarization routing
# -------------------------------------------------------------------


class TestSummarizationRouting:
    def test_no_summarizer_drops_oversized(self):
        reader = FakeReader({"big.py": "x " * 10000})
        builder = ContextBuilder(max_tokens=100)
        bundle = builder.build_bundle([("big.py", 1.0)], reader)
        assert bundle.summarized == ()
        assert "big.py" in bundle.dropped

    def test_summarizer_fills_summarized_manifest(self):
        # Content large enough to exceed the budget, but with a
        # trivial AST (comments only) so parsing is cheap.
        big_content = "# comment\n" * 5000  # ~50 KB
        reader = FakeReader({"big.py": big_content})
        builder = ContextBuilder(
            max_tokens=2000,
            summarizer=ContextSummarizer(),
        )
        bundle = builder.build_bundle([("big.py", 1.0)], reader)
        assert "big.py" in bundle.summarized
        assert "big.py" not in bundle.dropped
        assert "big.py" not in bundle.included

    def test_summarized_file_has_flag(self):
        big_content = "# comment\n" * 5000
        reader = FakeReader({"big.py": big_content})
        builder = ContextBuilder(
            max_tokens=2000,
            summarizer=ContextSummarizer(),
        )
        bundle = builder.build_bundle([("big.py", 1.0)], reader)
        assert len(bundle.files) == 1
        assert bundle.files[0].is_summarized is True

    def test_normal_file_not_flagged(self):
        reader = FakeReader({"small.py": "print('hi')"})
        builder = ContextBuilder(
            max_tokens=2000,
            summarizer=ContextSummarizer(),
        )
        bundle = builder.build_bundle([("small.py", 1.0)], reader)
        assert bundle.files[0].is_summarized is False

    def test_manifest_still_disjoint_with_summarizer(self):
        big_content = "# comment\n" * 5000
        reader = FakeReader({
            "small.py": "print('hi')",
            "big.py": big_content,
            "empty.py": "   ",
        })
        builder = ContextBuilder(
            max_tokens=2000,
            summarizer=ContextSummarizer(),
        )
        bundle = builder.build_bundle(
            [("small.py", 3.0), ("big.py", 2.0), ("empty.py", 1.0)],
            reader,
        )
        inc, drop, summ = (
            set(bundle.included),
            set(bundle.dropped),
            set(bundle.summarized),
        )
        assert inc.isdisjoint(drop)
        assert inc.isdisjoint(summ)
        assert drop.isdisjoint(summ)
        covered = inc | drop | summ
        assert covered == {"small.py", "big.py"}

    def test_summary_too_big_still_drops(self):
        # A pathological summary that doesn't fit the budget must
        # still be dropped (never included truncated).
        class HugeSummarizer:
            def summarize(self, path, content):  # noqa: ARG002
                from forgecode.core.context.summarizer import ContextSummary
                return ContextSummary(
                    path=path,
                    module_doc="word " * 10000,
                )

        reader = FakeReader({"big.py": "x " * 10000})
        builder = ContextBuilder(
            max_tokens=200,
            summarizer=HugeSummarizer(),  # type: ignore[arg-type]
        )
        bundle = builder.build_bundle([("big.py", 1.0)], reader)
        assert "big.py" in bundle.dropped
        assert bundle.summarized == ()
