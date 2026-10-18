# tests/benchmarks/context_ranking/test_ranker.py

"""Tests for benchmarks.context_ranking.ranker."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.benchmarks.context_ranking.loader import Dataset, Query
from forgecode.benchmarks.context_ranking.ranker import (
    benchmark_ranking,
    build_full_report,
)


# ---------------------------------------------------------------------------
# Minimal real workspace (no mocks for FileScanner/FileReader)
# ---------------------------------------------------------------------------


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A small workspace with 2 Python files."""
    (tmp_path / "auth.py").write_text(
        "def login(user, password):\n"
        "    return user == 'admin' and password == 'secret'\n"
    )
    (tmp_path / "utils.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n"
    )
    return tmp_path


@pytest.fixture
def dataset(workspace: Path) -> Dataset:
    """A dataset pointing to the workspace."""
    return Dataset(
        name="test",
        description="test dataset",
        root=workspace,
        queries=(
            Query(query="auth login", expected="auth.py"),
            Query(query="math add", expected="utils.py"),
        ),
    )


# ---------------------------------------------------------------------------
# benchmark_ranking — nominal
# ---------------------------------------------------------------------------


class TestBenchmarkRanking:
    def test_lexical_strategy_runs(self, dataset: Dataset):
        results = benchmark_ranking(dataset, strategies=["lexical"])
        assert "lexical" in results
        m = results["lexical"]
        assert m.n_queries == 2
        # hit@1 = 0.5 : auth.py is 1st on "auth login", but utils.py is 2nd on "math add"
        # (lexical gives structural bonuses to .py files, so both are always in top-k)
        assert m.hit_at_1 == 0.5
        assert m.hit_at_3 == 1.0

    def test_bm25_strategy_runs(self, dataset: Dataset):
        results = benchmark_ranking(dataset, strategies=["bm25"])
        assert "bm25" in results
        # bm25 should also find both files
        assert results["bm25"].n_queries == 2

    def test_all_default_strategies_run(self, dataset: Dataset):
        # sbert requires sentence-transformers; skip if not installed
        pytest.importorskip("sentence_transformers")
        results = benchmark_ranking(dataset)
        assert set(results.keys()) == {"lexical", "bm25", "sbert", "hybrid"}

    def test_specific_strategies(self, dataset: Dataset):
        results = benchmark_ranking(dataset, strategies=["lexical", "bm25"])
        assert set(results.keys()) == {"lexical", "bm25"}

    def test_deterministic(self, dataset: Dataset):
        r1 = benchmark_ranking(dataset, strategies=["lexical"])
        r2 = benchmark_ranking(dataset, strategies=["lexical"])
        assert r1["lexical"].as_dict() == r2["lexical"].as_dict()


# ---------------------------------------------------------------------------
# benchmark_ranking — edge cases
# ---------------------------------------------------------------------------


class TestBenchmarkRankingEdgeCases:
    def test_empty_workspace_raises(self, tmp_path: Path):
        empty = Dataset(
            name="empty",
            description="",
            root=tmp_path,
            queries=(Query(query="x", expected="x.py"),),
        )
        with pytest.raises(ValueError, match="No files found"):
            benchmark_ranking(empty, strategies=["lexical"])

    def test_top_k_too_small_raises(self, dataset: Dataset):
        with pytest.raises(ValueError, match="top_k must be >= 10"):
            benchmark_ranking(dataset, strategies=["lexical"], top_k=5)

    def test_empty_dataset(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("x = 1\n")
        ds = Dataset(
            name="empty",
            description="",
            root=tmp_path,
            queries=(),
        )
        results = benchmark_ranking(ds, strategies=["lexical"])
        assert results["lexical"].n_queries == 0


# ---------------------------------------------------------------------------
# build_full_report
# ---------------------------------------------------------------------------


class TestBuildFullReport:
    def test_report_structure(self, dataset: Dataset):
        report = build_full_report(dataset, strategies=["lexical"])
        assert report["dataset"] == "test"
        assert report["root"] == str(dataset.root)
        assert report["n_queries"] == 2
        assert "strategies" in report
        assert "lexical" in report["strategies"]
        # as_dict() fields
        lex = report["strategies"]["lexical"]
        assert "hit@1" in lex
        assert "mrr" in lex
        assert "n_queries" in lex

    def test_top_k_default_is_10(self, dataset: Dataset):
        """Default top_k must match benchmark_ranking default (10)."""
        report = build_full_report(dataset, strategies=["lexical"])
        assert report["top_k"] == 10

    def test_top_k_propagated(self, dataset: Dataset):
        """An explicit top_k must be exposed in the report."""
        report = build_full_report(
            dataset, strategies=["lexical"], top_k=20,
        )
        assert report["top_k"] == 20

    def test_top_k_too_small_raises(self, dataset: Dataset):
        """build_full_report must forward the top_k>=10 validation."""
        with pytest.raises(ValueError, match="top_k must be >= 10"):
            build_full_report(dataset, strategies=["lexical"], top_k=5)
