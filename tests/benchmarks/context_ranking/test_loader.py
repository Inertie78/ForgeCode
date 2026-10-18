# tests/benchmarks/context_ranking/test_loader.py

"""Tests for core.context.benchmarks.ranking.loader."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.benchmarks.context_ranking.loader import (
    Dataset,
    DatasetError,
    load_dataset,
)


def _write_dataset(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


# ---------------------------------------------------------------------------
# Valid datasets
# ---------------------------------------------------------------------------


class TestValidDataset:
    def test_loads_minimal_dataset(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": [
                {"query": "q1", "expected": "a.py"},
            ],
        })
        ds = load_dataset(path)
        assert isinstance(ds, Dataset)
        assert ds.name == "test"
        assert ds.root == Path("src")  # Keep as-is (relative path)
        assert ds.size == 1
        assert ds.queries[0].query == "q1"
        assert ds.queries[0].expected == "a.py"

    def test_loads_multiple_queries(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": [
                {"query": "q1", "expected": "a.py"},
                {"query": "q2", "expected": "b.py"},
            ],
        })
        ds = load_dataset(path)
        assert ds.size == 2

    def test_strips_whitespace(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "  test  ",
            "description": "  desc  ",
            "root": "  src  ",
            "queries": [
                {"query": "  q1  ", "expected": "  a.py  "},
            ],
        })
        ds = load_dataset(path)
        assert ds.name == "test"
        assert ds.queries[0].query == "q1"
        assert ds.queries[0].expected == "a.py"

    def test_deduplicates_queries(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": [
                {"query": "q1", "expected": "a.py"},
                {"query": "q1", "expected": "b.py"},  # duplicate
            ],
        })
        ds = load_dataset(path)
        assert ds.size == 1
        assert ds.queries[0].expected == "a.py"


# ---------------------------------------------------------------------------
# Invalid datasets
# ---------------------------------------------------------------------------


class TestInvalidDataset:
    def test_missing_file(self, tmp_path):
        with pytest.raises(DatasetError, match="not found"):
            load_dataset(tmp_path / "missing.json")

    def test_invalid_json(self, tmp_path):
        path = tmp_path / "ds.json"
        path.write_text("{ not json", encoding="utf-8")
        with pytest.raises(DatasetError, match="Failed to read"):
            load_dataset(path)

    def test_top_level_not_object(self, tmp_path):
        path = tmp_path / "ds.json"
        path.write_text("[]", encoding="utf-8")
        with pytest.raises(DatasetError, match="must be a JSON object"):
            load_dataset(path)

    def test_missing_name(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "description": "desc",
            "root": "src",
            "queries": [{"query": "q", "expected": "a.py"}],
        })
        with pytest.raises(DatasetError, match="'name'"):
            load_dataset(path)

    def test_missing_description(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "root": "src",
            "queries": [{"query": "q", "expected": "a.py"}],
        })
        with pytest.raises(DatasetError, match="'description'"):
            load_dataset(path)

    def test_missing_root(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "queries": [{"query": "q", "expected": "a.py"}],
        })
        with pytest.raises(DatasetError, match="'root'"):
            load_dataset(path)

    def test_queries_not_list(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": "not a list",
        })
        with pytest.raises(DatasetError, match="'queries'"):
            load_dataset(path)

    def test_queries_empty(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": [],
        })
        with pytest.raises(DatasetError, match="'queries'"):
            load_dataset(path)

    def test_query_missing_query_key(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": [{"expected": "a.py"}],
        })
        with pytest.raises(DatasetError, match="'query'"):
            load_dataset(path)

    def test_query_missing_expected_key(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": [{"query": "q"}],
        })
        with pytest.raises(DatasetError, match="'expected'"):
            load_dataset(path)

    def test_query_absolute_expected_path(self, tmp_path):
        path = tmp_path / "ds.json"
        _write_dataset(path, {
            "name": "test",
            "description": "desc",
            "root": "src",
            "queries": [{"query": "q", "expected": "/abs/a.py"}],
        })
        with pytest.raises(DatasetError, match="relative path"):
            load_dataset(path)
