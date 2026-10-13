# tests/benchmarks/agentic/test_run.py

"""Tests de benchmarks.agentic.run (CLI)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic
from forgecode.benchmarks.agentic.run import (
    DESC_TRUNCATE,
    build_parser,
    main,
    print_plan,
    print_specs,
    print_summary,
    print_tasks,
)
from forgecode.benchmarks.agentic.spec import LLMSpec


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _spec(spec_id: str = "s1", backend: str = "ollama") -> LLMSpec:
    """Construit une spec valide (model_path requis pour llama_cpp)."""
    kwargs: dict = {
        "spec_id": spec_id,
        "canonical_id": "test-canonical",
        "backend": backend,
        "model_id": "m",
    }
    if backend == "llama_cpp":
        kwargs["model_path"] = "/tmp/x.gguf"
    return LLMSpec(**kwargs)


def _task(tid: str = "t1", desc: str = "Une tâche") -> dict:
    return {"id": tid, "description": desc}


# ---------------------------------------------------------------------------
# PARSING
# ---------------------------------------------------------------------------


class TestParser:
    def test_default_values(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.runs == 1
        assert args.warmup == 0
        assert args.max_debug == 3
        assert args.timeout == 10.0
        assert args.spec is None
        assert args.task is None
        assert args.no_save is False
        assert args.quiet is False

    def test_spec_and_task(self):
        parser = build_parser()
        args = parser.parse_args(
            ["--spec", "s1", "--task", "fibonacci"]
        )
        assert args.spec == "s1"
        assert args.task == "fibonacci"

    def test_runs_and_warmup(self):
        parser = build_parser()
        args = parser.parse_args(["--runs", "3", "--warmup", "2"])
        assert args.runs == 3
        assert args.warmup == 2

    def test_quiet_short(self):
        parser = build_parser()
        args = parser.parse_args(["-q"])
        assert args.quiet is True

    def test_quiet_long(self):
        parser = build_parser()
        args = parser.parse_args(["--quiet"])
        assert args.quiet is True

    def test_list_specs(self):
        parser = build_parser()
        args = parser.parse_args(["--list-specs"])
        assert args.list_specs is True

    def test_list_tasks(self):
        parser = build_parser()
        args = parser.parse_args(["--list-tasks"])
        assert args.list_tasks is True

    def test_no_save(self):
        parser = build_parser()
        args = parser.parse_args(["--no-save"])
        assert args.no_save is True

    def test_specs_file(self):
        parser = build_parser()
        args = parser.parse_args(["--specs-file", "/tmp/x.json"])
        assert args.specs_file == Path("/tmp/x.json")


# ---------------------------------------------------------------------------
# AFFICHAGE
# ---------------------------------------------------------------------------


class TestPrintSpecs:
    def test_print_specs_lists_ids(self, capsys):
        specs = [
            _spec("a", "ollama"),
            _spec("b", "llama_cpp"),
        ]
        print_specs(specs)
        out = capsys.readouterr().out
        assert "a" in out
        assert "b" in out
        assert "ollama" in out
        assert "llama_cpp" in out
        assert "2 spec" in out

    def test_print_specs_shows_model_path_basename(self, capsys):
        spec = LLMSpec(
            spec_id="x",
            canonical_id="test-canonical",
            backend="llama_cpp",
            model_id="m",
            model_path="/home/user/models/foo.gguf",
        )
        print_specs([spec])
        out = capsys.readouterr().out
        assert "foo.gguf" in out


class TestPrintTasks:
    def test_print_tasks_truncates_description(self, capsys):
        long_desc = "x" * 200
        tasks = [_task("t1", long_desc)]
        print_tasks(tasks)
        out = capsys.readouterr().out
        assert "t1" in out
        assert "…" in out
        assert long_desc not in out

    def test_print_tasks_short_description_not_truncated(self, capsys):
        tasks = [_task("t1", "Court")]
        print_tasks(tasks)
        out = capsys.readouterr().out
        assert "Court" in out
        assert "…" not in out


class TestPrintPlan:
    def test_print_plan_shows_counts(self, capsys):
        specs = [_spec("a"), _spec("b")]
        tasks = [_task("t1"), _task("t2"), _task("t3")]
        print_plan(specs, tasks, runs=2)
        out = capsys.readouterr().out
        assert "2" in out
        assert "3" in out
        assert "6" in out
        assert "12" in out


class TestPrintSummary:
    def test_print_summary_no_alerts(self, capsys):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t", backend="ollama", device="auto"
        )
        cell.finalize()
        print_summary([cell], None, None)
        out = capsys.readouterr().out
        assert "✅" in out or "terminé" in out

    def test_print_summary_with_paths(self, capsys):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t", backend="ollama", device="auto"
        )
        cell.finalize()
        print_summary(
            [cell],
            report_path=Path("/tmp/report.md"),
            json_path=Path("/tmp/runs/x.json"),
        )
        out = capsys.readouterr().out
        assert "/tmp/report.md" in out
        assert "/tmp/runs/x.json" in out


# ---------------------------------------------------------------------------
# MAIN — modes spéciaux
# ---------------------------------------------------------------------------


class TestMainListSpecs:
    def test_list_specs_exit_zero(self, capsys):
        rc = main(["--list-specs"])
        out = capsys.readouterr().out
        assert rc == 0
        assert "spec" in out.lower()

    def test_list_specs_invalid_file(self, capsys, tmp_path):
        bad = tmp_path / "bad.json"
        bad.write_text("not json", encoding="utf-8")
        rc = main(["--list-specs", "--specs-file", str(bad)])
        err = capsys.readouterr().err
        assert rc == 1
        assert "❌" in err


class TestMainListTasks:
    def test_list_tasks_exit_zero(self, capsys):
        rc = main(["--list-tasks"])
        out = capsys.readouterr().out
        assert rc == 0
        assert "tâche" in out.lower() or "task" in out.lower()


# ---------------------------------------------------------------------------
# MAIN — validation des args (retourne int, pas SystemExit)
# ---------------------------------------------------------------------------


class TestMainArgValidation:
    def test_runs_zero_rejected(self, capsys):
        rc = main(["--runs", "0"])
        err = capsys.readouterr().err
        assert rc == 1
        assert "--runs" in err

    def test_warmup_negative_rejected(self, capsys):
        rc = main(["--warmup", "-1"])
        err = capsys.readouterr().err
        assert rc == 1
        assert "--warmup" in err

    def test_max_debug_negative_rejected(self, capsys):
        rc = main(["--max-debug", "-1"])
        err = capsys.readouterr().err
        assert rc == 1
        assert "--max-debug" in err

    def test_timeout_zero_rejected(self, capsys):
        rc = main(["--timeout", "0"])
        err = capsys.readouterr().err
        assert rc == 1
        assert "--timeout" in err


# ---------------------------------------------------------------------------
# MAIN — spec/task inconnus (retourne int, pas SystemExit)
# ---------------------------------------------------------------------------


class TestMainUnknownFilters:
    def test_unknown_spec_exit_1(self, capsys):
        rc = main(["--spec", "nonexistent-spec", "--no-save"])
        err = capsys.readouterr().err
        assert rc == 1
        assert "not found" in err or "introuvable" in err

    def test_unknown_task_exit_1(self, capsys):
        rc = main(["--task", "nonexistent-task", "--no-save"])
        err = capsys.readouterr().err
        assert rc == 1
        assert "introuvable" in err


# ---------------------------------------------------------------------------
# MAIN — exécution (patchée)
# ---------------------------------------------------------------------------


class TestMainExecution:
    def test_minimal_run_no_save(self, capsys):
        """Run avec --no-save sur 1 spec et 1 tâche, harness patché."""
        cell = CellSummaryAgentic(
            spec_id="llama3.1-8b-q4km-ollama",
            task_id="fibonacci",
            backend="ollama",
            device="auto",
        )
        cell.finalize()

        async def fake_run(**kwargs):
            return [cell]

        with patch(
            "forgecode.benchmarks.agentic.run.llm_mode.run_benchmark_agentic",
            side_effect=fake_run,
        ):
            rc = main(
                [
                    "--spec", "llama3.1-8b-q4km-ollama",
                    "--task", "fibonacci",
                    "--no-save",
                    "-q",
                ]
            )

        assert rc == 0
        out = capsys.readouterr().out
        assert "📋 Plan" not in out
        assert "terminé" in out.lower()

    def test_run_with_save(self, tmp_path, capsys):
        """Run avec sauvegarde du rapport."""
        cell = CellSummaryAgentic(
            spec_id="llama3.1-8b-q4km-ollama",
            task_id="fibonacci",
            backend="ollama",
            device="auto",
        )
        cell.finalize()

        async def fake_run(**kwargs):
            return [cell]

        report_path = tmp_path / "report.md"
        json_path = tmp_path / "runs" / "x.json"

        with patch(
            "forgecode.benchmarks.agentic.run.llm_mode.run_benchmark_agentic",
            side_effect=fake_run,
        ), patch(
            "forgecode.benchmarks.agentic.run.llm_mode.save_report",
            return_value=(report_path, json_path),
        ):
            rc = main(
                [
                    "--spec", "llama3.1-8b-q4km-ollama",
                    "--task", "fibonacci",
                    "-q",
                ]
            )

        assert rc == 0
        out = capsys.readouterr().out
        assert str(report_path) in out
        assert str(json_path) in out

    def test_run_with_errors_exit_1(self, capsys):
        """Une cellule avec erreur → code de sortie 1."""
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t", backend="ollama", device="auto"
        )
        cell.n_runs = 1
        cell.n_errors = 1

        async def fake_run(**kwargs):
            return [cell]

        with patch(
            "forgecode.benchmarks.agentic.run.llm_mode.run_benchmark_agentic",
            side_effect=fake_run,
        ):
            rc = main(
                [
                    "--spec", "llama3.1-8b-q4km-ollama",
                    "--task", "fibonacci",
                    "--no-save",
                    "-q",
                ]
            )

        assert rc == 1


# ---------------------------------------------------------------------------
# TRUNCATE
# ---------------------------------------------------------------------------


class TestTruncate:
    def test_short_text_unchanged(self):
        from forgecode.benchmarks.agentic.run import _truncate

        assert _truncate("hello") == "hello"

    def test_long_text_truncated(self):
        from forgecode.benchmarks.agentic.run import _truncate

        out = _truncate("x" * 100)
        assert len(out) == DESC_TRUNCATE
        assert out.endswith("…")

    def test_newlines_replaced(self):
        from forgecode.benchmarks.agentic.run import _truncate

        assert "\n" not in _truncate("a\nb\nc")


# ---------------------------------------------------------------------------
# MODE ORCH
# ---------------------------------------------------------------------------


class TestModeOrch:
    def test_mode_default_is_llm(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.mode == "llm"

    def test_mode_orch(self):
        parser = build_parser()
        args = parser.parse_args(["--mode", "orch"])
        assert args.mode == "orch"

    def test_mode_invalid(self):
        parser = build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["--mode", "invalid"])

    def test_models_config(self):
        parser = build_parser()
        args = parser.parse_args(
            ["--models-config", "/tmp/models.json"]
        )
        assert args.models_config == Path("/tmp/models.json")

    def test_spec_orch(self):
        parser = build_parser()
        args = parser.parse_args(["--spec-orch", "orch::x.json"])
        assert args.spec_orch == "orch::x.json"

    def test_orch_unknown_spec(self, capsys):
        rc = main(
            [
                "--mode", "orch",
                "--spec-orch", "orch::nonexistent.json",
                "--no-save", "-q",
            ]
        )
        err = capsys.readouterr().err
        assert rc == 1
        assert "not found" in err or "introuvable" in err
