# tests/benchmarks/agentic/test_report.py

"""Tests de benchmarks.agentic.report."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic
from forgecode.benchmarks.agentic.report import (
    Alert,
    aggregate_by_spec,
    aggregate_by_task,
    compute_alerts,
    render_markdown,
    save_report,
)
from forgecode.benchmarks.agentic.scorer import WorkflowScore, WorkflowStep
from forgecode.benchmarks.agentic.sandbox import SandboxResult
from forgecode.benchmarks.agentic.spec import LLMSpec
from forgecode.benchmarks.agentic.workflow_llm import WorkflowResult


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _make_cell(
    spec_id: str = "s1",
    task_id: str = "t1",
    backend: str = "ollama",
    device: str = "auto",
    *,
    n_runs: int = 1,
    success: bool = True,
    score: float = 1.0,
    turns: int = 3,
    reviewer_verdict: str | None = "ok",
    reviewer_agrees: bool | None = True,
    with_debugger: bool = False,
    markdown_stripped: bool = False,
) -> CellSummaryAgentic:
    cell = CellSummaryAgentic(
        spec_id=spec_id, task_id=task_id, backend=backend, device=device
    )
    for _ in range(n_runs):
        steps = [
            WorkflowStep("planner", code="plan"),
            WorkflowStep("coder", code="def f(): pass"),
        ]
        if with_debugger:
            steps.append(WorkflowStep("debugger", code="def f(): pass"))
        # On ajoute une sandbox à la dernière étape "code"
        sb = SandboxResult(
            passed=success,
            exit_code=0 if success else 1,
            stdout="",
            stderr="",
            duration_s=0.5,
            markdown_stripped=markdown_stripped,
        )
        steps[1].sandbox = sb
        cell.runs.append(
            WorkflowResult(
                task_id=task_id,
                score=WorkflowScore(
                    success_final=success,
                    score_final=score,
                    turns=turns,
                    reviewer_verdict=reviewer_verdict,
                    reviewer_agrees_with_sandbox=reviewer_agrees,
                ),
                steps=steps,
            )
        )
    cell.finalize()
    return cell


# ---------------------------------------------------------------------------
# ALERTES
# ---------------------------------------------------------------------------


class TestAlerts:
    def test_no_alerts_on_perfect_run(self):
        cells = [_make_cell()]
        alerts = compute_alerts(cells)
        assert len(alerts) == 11  # 9 + 2 qualité (régression + complexité)
        assert all(isinstance(a, Alert) for a in alerts)
        assert all(a.level == "ok" for a in alerts)

    def test_reviewer_false_negative_warn(self):
        """Reviewer dit 'ko' alors que la sandbox passe → alerte."""
        from forgecode.benchmarks.agentic.workflow_llm import WorkflowResult
        from forgecode.benchmarks.agentic.scorer import WorkflowScore

        cell = CellSummaryAgentic(
            spec_id="s", task_id="t", backend="ollama", device="auto"
        )
        cell.runs.append(
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(
                    success_final=True,
                    reviewer_verdict="ko",
                    reviewer_false_negative=True,
                ),
            )
        )
        cell.finalize()
        alerts = compute_alerts([cell])
        labels = [a.label for a in alerts if a.level == "warn"]
        assert "Reviewer faux négatifs" in labels

    def test_no_runs(self):
        cell = CellSummaryAgentic(spec_id="s", task_id="t")
        cell.finalize()
        alerts = compute_alerts([cell])
        assert len(alerts) == 1
        assert alerts[0].level == "warn"
        assert "Aucun run" in alerts[0].label

    def test_debugger_warn(self):
        cells = [_make_cell(with_debugger=True)]
        alerts = compute_alerts(cells)
        labels = [a.label for a in alerts if a.level == "warn"]
        assert "Debugger utilisé" in labels

    def test_low_score_warn(self):
        cells = [_make_cell(score=0.3)]
        alerts = compute_alerts(cells)
        labels = [a.label for a in alerts if a.level == "warn"]
        assert any("Score faible" in lb for lb in labels)

    def test_markdown_stripped_warn(self):
        cells = [_make_cell(markdown_stripped=True)]
        alerts = compute_alerts(cells)
        labels = [a.label for a in alerts if a.level == "warn"]
        assert "Markdown strippé" in labels

    def test_alert_has_action_when_warn(self):
        cells = [_make_cell(markdown_stripped=True)]
        alerts = compute_alerts(cells)
        warn = [a for a in alerts if a.label == "Markdown strippé"][0]
        assert warn.level == "warn"
        assert warn.action != ""

    def test_alert_markdown_rendering(self):
        alert = Alert("warn", "Test", "50%", "Faire X")
        md = alert.to_markdown()
        assert "⚠️" in md
        assert "Faire X" in md

        alert_ok = Alert("ok", "Test", "0%")
        assert "✅" in alert_ok.to_markdown()
        assert "Faire" not in alert_ok.to_markdown()

    def test_reviewer_false_positive_warn(self):
        """Un run avec reviewer_false_positive → alerte."""
        from forgecode.benchmarks.agentic.workflow_llm import WorkflowResult
        from forgecode.benchmarks.agentic.scorer import WorkflowScore

        cell = CellSummaryAgentic(
            spec_id="s", task_id="t", backend="ollama", device="auto"
        )
        cell.runs.append(
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(
                    success_final=False,
                    reviewer_verdict="ok",
                    reviewer_false_positive=True,
                ),
            )
        )
        cell.finalize()
        alerts = compute_alerts([cell])
        labels = [a.label for a in alerts if a.level == "warn"]
        assert "Reviewer faux positifs" in labels

# ---------------------------------------------------------------------------
# AGRÉGATION
# ---------------------------------------------------------------------------


class TestAggregation:
    def test_by_spec_two_specs(self):
        cells = [
            _make_cell(spec_id="a", task_id="t1", score=1.0),
            _make_cell(spec_id="a", task_id="t2", score=0.8),
            _make_cell(spec_id="b", task_id="t1", score=0.6),
        ]
        rows = aggregate_by_spec(cells)
        assert len(rows) == 2
        assert rows[0]["spec_id"] == "a"
        assert abs(rows[0]["score"] - 0.9) < 1e-6
        assert rows[1]["spec_id"] == "b"
        assert abs(rows[1]["score"] - 0.6) < 1e-6

    def test_by_task_groups_correctly(self):
        cells = [
            _make_cell(spec_id="a", task_id="t1"),
            _make_cell(spec_id="b", task_id="t1"),
            _make_cell(spec_id="a", task_id="t2"),
        ]
        by_task = aggregate_by_task(cells)
        assert set(by_task.keys()) == {"t1", "t2"}
        assert len(by_task["t1"]) == 2
        assert len(by_task["t2"]) == 1

    def test_by_task_sorted_by_spec_id(self):
        cells = [
            _make_cell(spec_id="b", task_id="t1"),
            _make_cell(spec_id="a", task_id="t1"),
        ]
        by_task = aggregate_by_task(cells)
        assert by_task["t1"][0].spec_id == "a"
        assert by_task["t1"][1].spec_id == "b"


# ---------------------------------------------------------------------------
# RENDU
# ---------------------------------------------------------------------------


class TestRender:
    def test_render_empty(self):
        md = render_markdown([])
        assert "# Benchmark agentique" in md
        assert "## 🚨 Alertes" in md

    def test_render_full(self):
        cells = [
            _make_cell(spec_id="a", task_id="fibonacci"),
            _make_cell(spec_id="b", task_id="fibonacci"),
            _make_cell(spec_id="a", task_id="bug_fix"),
        ]
        md = render_markdown(
            cells,
            specs=[
                LLMSpec(spec_id="a", canonical_id="test-canonical", backend="ollama", model_id="m"),
                LLMSpec(spec_id="b", canonical_id="test-canonical", backend="ollama", model_id="m"),
            ],
            runs=1,
        )
        # Sections principales
        assert "## 🚨 Alertes" in md
        assert "## 📊 Résumé par spec" in md
        assert "## 📋 Détail par tâche" in md
        assert "## 🔍 Détails techniques" in md
        # Détail par tâche : les 2 tâches présentes
        assert "### fibonacci" in md
        assert "### bug_fix" in md
        # Résumé : les 2 specs présentes
        assert "| a |" in md or "| a " in md
        assert "| b |" in md or "| b " in md

    def test_render_timestamped(self):
        cells = [_make_cell()]
        when = datetime(2026, 1, 15, 10, 30)
        md = render_markdown(cells, generated_at=when)
        assert "2026-01-15 10:30" in md

    def test_render_with_specs_table(self):
        cells = [_make_cell()]
        specs = [
            LLMSpec(spec_id="s", canonical_id="test-canonical", backend="ollama", model_id="m1"),
        ]
        md = render_markdown(cells, specs=specs)
        assert "| spec_id | backend | model_id" in md
        assert "| s | ollama | m1 |" in md


# ---------------------------------------------------------------------------
# PERSISTANCE
# ---------------------------------------------------------------------------


class TestSaveReport:
    def test_save_writes_markdown_and_json(self, tmp_path: Path):
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "runs"
        cells = [_make_cell()]

        md_path, json_path = save_report(
            cells,
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 30, 0),
        )

        assert md_path.exists()
        assert json_path.exists()
        assert "2026-01-15" in json_path.name

        # JSON est bien formé
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        assert payload["runs"] == 1
        assert payload["n_cells"] == 1
        assert "cells" in payload
        assert len(payload["cells"]) == 1

    def test_save_creates_symlink(self, tmp_path: Path):
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "runs"
        cells = [_make_cell()]

        _, json_path = save_report(
            cells,
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 30, 0),
        )

        current = runs_dir / "current.json"
        assert current.exists()
        # Si symlink, il pointe vers le bon fichier
        if current.is_symlink():
            assert current.resolve() == json_path.resolve()

    def test_save_overwrites_markdown(self, tmp_path: Path):
        report_path = tmp_path / "report.md"
        runs_dir = tmp_path / "runs"

        save_report(
            [_make_cell(task_id="t1")],
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 0, 0),
        )
        first = report_path.read_text(encoding="utf-8")

        save_report(
            [_make_cell(task_id="t2")],
            report_path=report_path,
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 11, 0, 0),
        )
        second = report_path.read_text(encoding="utf-8")

        assert "t1" in first
        assert "t2" in second
        assert "t1" not in second

    def test_save_archives_separate_json(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        save_report(
            [_make_cell()],
            report_path=tmp_path / "report.md",
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 10, 0, 0),
        )
        save_report(
            [_make_cell()],
            report_path=tmp_path / "report.md",
            runs_dir=runs_dir,
            generated_at=datetime(2026, 1, 15, 11, 0, 0),
        )

        json_files = sorted(runs_dir.glob("*.json"))
        assert len(json_files) == 3  # 2 horodatés + current.json
