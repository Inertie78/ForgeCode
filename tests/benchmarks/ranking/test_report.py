# tests/benchmarks/ranking/test_report.py

"""Tests de benchmarks.ranking.report."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from forgecode.benchmarks.ranking.ranker import (
    PROFILE_LABELS,
    RankedCell,
)
from forgecode.benchmarks.ranking.report import (
    render_markdown,
    save_report,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _cell(spec_id: str, **kwargs) -> RankedCell:
    return RankedCell(spec_id=spec_id, **kwargs)


def _sample_cells() -> list[RankedCell]:
    return [
        _cell(
            "ollama-llama3.1-8b",
            score_simple=0.9,
            score_agentic=0.8,
            success_rate=0.85,
            latency_s=1.3,
            tok_per_s=47.0,
            turns_mean=3.2,
            tokens_total=1500,
        ),
        _cell(
            "llamacpp-llama3.1-8b-gpu",
            score_simple=0.9,
            score_agentic=0.85,
            success_rate=0.90,
            latency_s=1.1,
            tok_per_s=60.0,
            turns_mean=3.0,
            tokens_total=1400,
        ),
        _cell(
            "llamacpp-llama3.1-8b-cpu",
            score_simple=0.8,
            score_agentic=0.6,
            success_rate=0.65,
            latency_s=8.0,
            tok_per_s=8.0,
            turns_mean=4.5,
            tokens_total=2000,
        ),
    ]


# ---------------------------------------------------------------------------
# RENDU
# ---------------------------------------------------------------------------


class TestRender:
    def test_empty(self):
        md = render_markdown([])
        assert "# Classement pondéré" in md
        assert "Aucune donnée" in md

    def test_full_report(self):
        md = render_markdown(_sample_cells())
        # Sections
        assert "# Classement pondéré" in md
        assert "## 🏆 Recommandations" in md
        assert "## 📊 Classement par profil" in md
        assert "## 🔍 Détails techniques" in md
        # Les 4 profils apparaissent
        for prof in ("quality", "speed", "economy", "balanced"):
            assert f"`{prof}`" in md
        # Les 3 modèles apparaissent
        assert "ollama-llama3.1-8b" in md
        assert "llamacpp-llama3.1-8b-gpu" in md
        assert "llamacpp-llama3.1-8b-cpu" in md

    def test_timestamped(self):
        when = datetime(2026, 1, 15, 10, 30)
        md = render_markdown(_sample_cells(), generated_at=when)
        assert "2026-01-15 10:30" in md

    def test_recommendation_table(self):
        md = render_markdown(_sample_cells())
        assert "| Profil | Modèle recommandé | Composite |" in md

    def test_weights_table(self):
        md = render_markdown(_sample_cells())
        assert "| Métrique | Poids |" in md

    def test_profile_labels_present(self):
        """Les libellés humains des profils apparaissent dans le rapport."""
        md = render_markdown(_sample_cells())
        for label in PROFILE_LABELS.values():
            assert label in md


# ---------------------------------------------------------------------------
# PERSISTANCE
# ---------------------------------------------------------------------------


class TestSaveReport:
    def test_save_writes_both_files(self, tmp_path: Path):
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "runs"
        cells = _sample_cells()

        md_path, json_path = save_report(
            cells,
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 30, 0),
        )

        assert md_path.exists()
        assert json_path.exists()
        assert "2026-01-15" in json_path.name

    def test_json_payload_shape(self, tmp_path: Path):
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "runs"

        _, json_path = save_report(
            _sample_cells(),
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 30, 0),
        )

        payload = json.loads(json_path.read_text(encoding="utf-8"))
        assert set(payload.keys()) == {
            "generated_at",
            "profile",
            "n_cells",
            "cells",
            "rankings",
            "recommendations",
        }
        assert payload["n_cells"] == 3
        assert set(payload["rankings"].keys()) == {
            "quality", "speed", "economy", "balanced",
        }
        assert len(payload["recommendations"]) == 4

    def test_symlink_created(self, tmp_path: Path):
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "runs"

        _, json_path = save_report(
            _sample_cells(),
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 30, 0),
        )

        current = runs_dir / "current.json"
        assert current.exists()
        if current.is_symlink():
            assert current.resolve() == json_path.resolve()

    def test_markdown_overwritten(self, tmp_path: Path):
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "runs"

        save_report(
            [_cell("aaa-unique", score_agentic=0.5)],
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 0, 0),
        )
        first = report_path.read_text(encoding="utf-8")

        save_report(
            [_cell("bbb-unique", score_agentic=0.9)],
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 11, 0, 0),
        )
        second = report_path.read_text(encoding="utf-8")

        assert "aaa-unique" in first
        assert "bbb-unique" in second
        assert "aaa-unique" not in second
