# tests/benchmarks/context_ranking/test_report.py

"""Tests for the ranking report renderers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.benchmarks.context_ranking.report import (
    render_json,
    render_markdown,
    write_report,
)


@pytest.fixture()
def sample_report() -> dict:
    return {
        "dataset": "forgecode_queries",
        "root": "src/forgecode",
        "n_queries": 30,
        "strategies": {
            "lexical": {
                "hit@1": 0.300,
                "hit@3": 0.500,
                "hit@5": 0.500,
                "mrr": 0.407,
                "ndcg@10": 0.461,
                "n_queries": 30,
            },
            "sbert": {
                "hit@1": 0.367,
                "hit@3": 0.700,
                "hit@5": 0.700,
                "mrr": 0.543,
                "ndcg@10": 0.628,
                "n_queries": 30,
            },
        },
    }


def test_render_markdown_contains_header_and_rows(sample_report: dict) -> None:
    md = render_markdown(sample_report)
    assert "# Ranking benchmark: `forgecode_queries`" in md
    assert "`src/forgecode`" in md
    assert "| Strategy | hit@1 | hit@3 | hit@5 | mrr | ndcg@10 |" in md
    # Rows in canonical order
    assert "| `lexical` |" in md
    assert "| `sbert` |" in md
    # Values formatted with 3 decimals
    assert "0.367" in md
    assert "0.628" in md


def test_render_markdown_empty_strategies() -> None:
    report = {
        "dataset": "x",
        "root": ".",
        "n_queries": 0,
        "strategies": {},
    }
    md = render_markdown(report)
    assert "_No strategies were evaluated._" in md


def test_render_json_roundtrip(sample_report: dict) -> None:
    text = render_json(sample_report)
    parsed = json.loads(text)
    assert parsed["dataset"] == "forgecode_queries"
    assert parsed["strategies"]["sbert"]["ndcg@10"] == 0.628


def test_write_report_markdown(
    sample_report: dict, tmp_path: Path
) -> None:
    out = tmp_path / "report.md"
    written = write_report(sample_report, out, fmt="markdown")
    assert written == out
    content = out.read_text(encoding="utf-8")
    assert "# Ranking benchmark" in content


def test_write_report_json(sample_report: dict, tmp_path: Path) -> None:
    out = tmp_path / "sub" / "report.json"
    write_report(sample_report, out, fmt="json")
    assert out.is_file()
    parsed = json.loads(out.read_text(encoding="utf-8"))
    assert parsed["n_queries"] == 30


def test_write_report_unknown_format(
    sample_report: dict, tmp_path: Path
) -> None:
    with pytest.raises(ValueError, match="Unknown report format"):
        write_report(sample_report, tmp_path / "x", fmt="yaml")

def test_render_markdown_includes_top_k(sample_report: dict) -> None:
    """top_k is rendered when present."""
    report = {**sample_report, "top_k": 5}
    md = render_markdown(report)
    assert "- **Top-k**: 5" in md


def test_render_markdown_without_top_k(sample_report: dict) -> None:
    """Backward compat: no top_k key → no Top-k line."""
    md = render_markdown(sample_report)  # fixture has no top_k
    assert "Top-k" not in md
