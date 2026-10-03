# tests/benchmarks/ranking/test_loader.py

"""Tests de benchmarks.ranking.loader."""

from __future__ import annotations

import json
from pathlib import Path

from forgecode.benchmarks.ranking.loader import (
    load_agentic_cells,
    load_all_cells,
    load_simple_cells,
    merge_cells,
)
from forgecode.benchmarks.ranking.ranker import RankedCell


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _agentic_payload() -> dict:
    return {
        "generated_at": "2026-09-26T10:00:00",
        "runs": 1,
        "warmup": 0,
        "n_cells": 2,
        "cells": [
            {
                "spec_id": "ollama-llama3.1-8b",
                "task_id": "fibonacci",
                "score_mean": 1.0,
                "pass_rate": 1.0,
                "turns_mean": 3.0,
                "errors_fixed_mean": 0.0,
                "total_tokens": 0,
            },
            {
                "spec_id": "ollama-llama3.1-8b",
                "task_id": "bug_fix",
                "score_mean": 0.8,
                "pass_rate": 1.0,
                "turns_mean": 4.0,
                "errors_fixed_mean": 1.0,
                "total_tokens": 0,
            },
            {
                "spec_id": "llamacpp-gpu",
                "task_id": "fibonacci",
                "score_mean": 1.0,
                "pass_rate": 1.0,
                "turns_mean": 3.0,
                "errors_fixed_mean": 0.0,
                "total_tokens": 0,
            },
        ],
    }


def _simple_payload() -> dict:
    return {
        "generated_at": "2026-09-25T20:00:00",
        "cells": [
            {
                "spec_id": "ollama-llama3.1-8b",
                "score_mean": 0.9,
                "latency_mean_s": 1.3,
                "tokens_per_s_mean": 47.0,
            },
        ],
    }


# ---------------------------------------------------------------------------
# AGENTIC
# ---------------------------------------------------------------------------


class TestLoadAgenticCells:
    def test_missing_dir_returns_empty(self, tmp_path: Path):
        assert load_agentic_cells(tmp_path / "nope") == []

    def test_current_json_priority(self, tmp_path: Path):
        runs = tmp_path / "runs"
        _write_json(runs / "current.json", _agentic_payload())
        cells = load_agentic_cells(runs)
        assert len(cells) == 2  # 2 specs distincts

    def test_aggregation_by_spec(self, tmp_path: Path):
        runs = tmp_path / "runs"
        _write_json(runs / "current.json", _agentic_payload())
        cells = load_agentic_cells(runs)

        by_id = {c.spec_id: c for c in cells}
        ollama = by_id["ollama-llama3.1-8b"]
        # 2 tâches : score 1.0 et 0.8 → moyenne 0.9
        assert abs(ollama.score_agentic - 0.9) < 1e-6
        assert abs(ollama.turns_mean - 3.5) < 1e-6

    def test_invalid_json_returns_empty(self, tmp_path: Path):
        runs = tmp_path / "runs"
        runs.mkdir(parents=True)
        (runs / "current.json").write_text("not json", encoding="utf-8")
        assert load_agentic_cells(runs) == []


# ---------------------------------------------------------------------------
# SIMPLE
# ---------------------------------------------------------------------------


class TestLoadSimpleCells:
    def test_missing_dir_returns_empty(self, tmp_path: Path):
        assert load_simple_cells(tmp_path / "nope") == []

    def test_basic_load(self, tmp_path: Path):
        runs = tmp_path / "runs"
        _write_json(runs / "current.json", _simple_payload())
        cells = load_simple_cells(runs)
        assert len(cells) == 1
        assert cells[0].spec_id == "ollama-llama3.1-8b"
        assert cells[0].latency_s == 1.3
        assert cells[0].tok_per_s == 47.0

    def test_fallback_spec_id_from_backend_model(self, tmp_path: Path):
        runs = tmp_path / "runs"
        _write_json(
            runs / "current.json",
            {
                "cells": [
                    {
                        "backend": "ollama",
                        "model_name": "llama3.1:8b",
                        "score_mean": 0.9,
                    }
                ]
            },
        )
        cells = load_simple_cells(runs)
        assert cells[0].spec_id == "ollama::llama3.1:8b"


# ---------------------------------------------------------------------------
# MERGE
# ---------------------------------------------------------------------------


class TestMergeCells:
    def test_merge_same_spec_id(self):
        a = [RankedCell(spec_id="x", score_agentic=0.8)]
        s = [RankedCell(spec_id="x", score_simple=0.9, latency_s=1.0)]
        merged = merge_cells(a, s)
        assert len(merged) == 1
        assert merged[0].score_agentic == 0.8
        assert merged[0].score_simple == 0.9
        assert merged[0].latency_s == 1.0

    def test_merge_disjoint(self):
        a = [RankedCell(spec_id="a", score_agentic=0.5)]
        s = [RankedCell(spec_id="b", score_simple=0.9)]
        merged = merge_cells(a, s)
        assert len(merged) == 2
        ids = {c.spec_id for c in merged}
        assert ids == {"a", "b"}

    def test_merge_sorted_by_spec_id(self):
        a = [RankedCell(spec_id="z"), RankedCell(spec_id="a")]
        s = [RankedCell(spec_id="m")]
        merged = merge_cells(a, s)
        assert [c.spec_id for c in merged] == ["a", "m", "z"]

    def test_merge_empty(self):
        assert merge_cells([], []) == []


# ---------------------------------------------------------------------------
# LOAD_ALL
# ---------------------------------------------------------------------------


class TestLoadAll:
    def test_nothing_available(self, tmp_path: Path):
        assert load_all_cells(
            agentic_runs_dir=tmp_path / "nope",
            simple_runs_dir=tmp_path / "nope2",
        ) == []

    def test_both_available(self, tmp_path: Path):
        a_dir = tmp_path / "agentic"
        s_dir = tmp_path / "simple"
        _write_json(a_dir / "current.json", _agentic_payload())
        _write_json(s_dir / "current.json", _simple_payload())

        cells = load_all_cells(
            agentic_runs_dir=a_dir,
            simple_runs_dir=s_dir,
        )
        assert len(cells) == 2
        by_id = {c.spec_id: c for c in cells}
        ollama = by_id["ollama-llama3.1-8b"]
        # Métriques des deux sources fusionnées
        assert ollama.score_agentic > 0
        assert ollama.score_simple > 0
        assert ollama.latency_s > 0
