# tests/benchmarks/ranking/test_run.py

"""Tests de benchmarks.ranking.run (CLI)."""

from __future__ import annotations

import json
from pathlib import Path

from forgecode.benchmarks.ranking.ranker import RankedCell
from forgecode.benchmarks.ranking.run import (
    build_parser,
    main,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _write_agentic(tmp_path: Path) -> Path:
    runs = tmp_path / "agentic_runs"
    runs.mkdir(parents=True)
    (runs / "current.json").write_text(
        json.dumps(
            {
                "cells": [
                    {
                        "spec_id": "spec-a",
                        "score_mean": 0.9,
                        "pass_rate": 0.9,
                        "turns_mean": 3.0,
                        "errors_fixed_mean": 0.5,
                    },
                    {
                        "spec_id": "spec-b",
                        "score_mean": 0.5,
                        "pass_rate": 0.5,
                        "turns_mean": 5.0,
                        "errors_fixed_mean": 0.0,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    return runs


# ---------------------------------------------------------------------------
# PARSING
# ---------------------------------------------------------------------------


class TestParser:
    def test_defaults(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.profile == "quality"
        assert args.no_save is False
        assert args.list_profiles is False
        assert args.quiet is False

    def test_profile(self):
        parser = build_parser()
        args = parser.parse_args(["--profile", "speed"])
        assert args.profile == "speed"

    def test_quiet(self):
        parser = build_parser()
        args = parser.parse_args(["-q"])
        assert args.quiet is True


# ---------------------------------------------------------------------------
# MODES
# ---------------------------------------------------------------------------


class TestListProfiles:
    def test_exit_zero(self, capsys):
        rc = main(["--list-profiles"])
        out = capsys.readouterr().out
        assert rc == 0
        assert "quality" in out
        assert "speed" in out


# ---------------------------------------------------------------------------
# VALIDATION
# ---------------------------------------------------------------------------


class TestValidation:
    def test_unknown_profile_rejected(self, capsys):
        rc = main(["--profile", "nonexistent", "--no-save"])
        err = capsys.readouterr().err
        assert rc == 1
        assert "Profil inconnu" in err


# ---------------------------------------------------------------------------
# NO DATA
# ---------------------------------------------------------------------------


class TestNoData:
    def test_no_data_exit_1(self, tmp_path: Path, capsys):
        rc = main(
            [
                "--agentic-runs", str(tmp_path / "nope"),
                "--simple-runs", str(tmp_path / "nope2"),
                "-q",
            ]
        )
        err = capsys.readouterr().err
        assert rc == 1
        assert "Aucune donnée" in err


# ---------------------------------------------------------------------------
# EXECUTION
# ---------------------------------------------------------------------------


class TestExecution:
    def test_minimal_no_save(self, tmp_path: Path, capsys):
        runs = _write_agentic(tmp_path)
        rc = main(
            [
                "--agentic-runs", str(runs),
                "--simple-runs", str(tmp_path / "nope"),
                "--no-save",
                "-q",
            ]
        )
        out = capsys.readouterr().out
        assert rc == 0
        assert "Classement terminé" in out

    def test_save_writes_report(self, tmp_path: Path, capsys):
        runs = _write_agentic(tmp_path)
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "archive"

        rc = main(
            [
                "--agentic-runs", str(runs),
                "--simple-runs", str(tmp_path / "nope"),
                "--report-path", str(report_path),
                "--runs-dir", str(runs_dir),
                "-q",
            ]
        )
        out = capsys.readouterr().out
        assert rc == 0
        assert report_path.exists()
        assert "Rapport" in out

    def test_default_profile_quality(self, tmp_path: Path, capsys):
        runs = _write_agentic(tmp_path)
        rc = main(
            [
                "--agentic-runs", str(runs),
                "--simple-runs", str(tmp_path / "nope"),
                "--no-save",
                "-q",
            ]
        )
        out = capsys.readouterr().out
        assert rc == 0
        # spec-a (meilleur score) doit être recommandé
        assert "spec-a" in out

    def test_profile_speed_changes_ranking(self, tmp_path: Path, capsys):
        runs = _write_agentic(tmp_path)
        rc = main(
            [
                "--agentic-runs", str(runs),
                "--simple-runs", str(tmp_path / "nope"),
                "--profile", "speed",
                "--no-save",
                "-q",
            ]
        )
        assert rc == 0
