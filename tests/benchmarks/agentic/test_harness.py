# tests/benchmarks/agentic/test_harness.py

"""Tests de benchmarks.agentic.harness (avec FakeLLM, pas de GPU)."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from forgecode.benchmarks.agentic.harness import (
    CellSummaryAgentic,
    run_benchmark_agentic,
)
from forgecode.benchmarks.agentic.spec import LLMSpec
from forgecode.benchmarks.agentic.workflow_llm import WorkflowResult
from forgecode.benchmarks.agentic.scorer import WorkflowScore


# ---------------------------------------------------------------------------
# FAKE LLM
# ---------------------------------------------------------------------------


GOOD_CODE = (
    'def fibonacci(n: int) -> int:\n'
    '    """Retourne le n-ième nombre de Fibonacci."""\n'
    "    if n < 2:\n"
    "        return n\n"
    "    a, b = 0, 1\n"
    "    for _ in range(n):\n"
    "        a, b = b, a + b\n"
    "    return a\n"
)

GOOD_TESTS = (
    "from solution import fibonacci\n"
    "def test_0(): assert fibonacci(0) == 0\n"
    "def test_1(): assert fibonacci(1) == 1\n"
    "def test_10(): assert fibonacci(10) == 55\n"
)

GOOD_REVIEW = '{"verdict": "ok", "comment": "clean"}'


class FakeLLMFactory:
    """FakeLLM qui se réinitialise à chaque build_llm()."""

    def __init__(self):
        self.call_count = 0

    def __call__(self):
        from forgecode.models.core import CompletionRequest, CompletionResponse, LLMConfig

        factory = self

        class _FakeLLM:
            def __init__(self):
                self.config = LLMConfig(model_name="fake")
                self._responses = [
                    "plan", GOOD_CODE, GOOD_TESTS, GOOD_REVIEW,
                ]
                self._idx = 0

            async def complete(self, request: CompletionRequest):
                factory.call_count += 1
                text = self._responses[self._idx % len(self._responses)]
                self._idx += 1
                return CompletionResponse(text=text)

        return _FakeLLM()


# ---------------------------------------------------------------------------
# CellSummaryAgentic
# ---------------------------------------------------------------------------


class TestCellSummaryAgentic:
    def test_empty_runs(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t", backend="ollama", device="auto"
        )
        cell.finalize()
        assert cell.n_runs == 0
        assert cell.pass_rate == 0.0
        assert cell.score_mean == 0.0

    def test_finalize_single_success(self):
        cell = CellSummaryAgentic(spec_id="s", task_id="t")
        cell.runs = [
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(
                    success_final=True,
                    score_final=1.0,
                    turns=3,
                    reviewer_verdict="ok",
                    reviewer_agrees_with_sandbox=True,
                ),
            )
        ]
        cell.finalize()
        assert cell.n_runs == 1
        assert cell.pass_rate == 1.0
        assert cell.score_mean == 1.0
        assert cell.reviewer_ok_rate == 1.0
        assert cell.reviewer_agreement_rate == 1.0
        assert cell.debugger_used_rate == 0.0

    def test_finalize_mixed(self):
        cell = CellSummaryAgentic(spec_id="s", task_id="t")
        cell.runs = [
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(
                    success_final=True, score_final=1.0, turns=3,
                ),
            ),
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(
                    success_final=False, score_final=0.4, turns=5,
                ),
            ),
        ]
        cell.finalize()
        assert cell.n_runs == 2
        assert cell.pass_rate == 0.5
        assert abs(cell.score_mean - 0.7) < 1e-6
        assert cell.turns_mean == 4.0

    def test_finalize_ignores_errored_runs(self):
        cell = CellSummaryAgentic(spec_id="s", task_id="t")
        cell.runs = [
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(success_final=True, score_final=1.0),
            ),
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(),
                error="boom",
            ),
        ]
        cell.finalize()
        assert cell.n_runs == 2
        assert cell.n_errors == 1
        assert cell.pass_rate == 1.0  # seul le run valide compte

    def test_to_dict_shape(self):
        cell = CellSummaryAgentic(
            spec_id="s", task_id="t", backend="ollama", device="auto"
        )
        cell.finalize()
        d = cell.to_dict()
        assert set(d.keys()) == {
            "spec_id", "task_id", "backend", "device",
            "n_runs", "n_errors",
            "pass_rate", "score_mean", "score_stdev",
            "turns_mean", "errors_found_mean", "errors_fixed_mean",
            "false_positives_mean",
            "reviewer_ok_rate", "reviewer_agreement_rate",
            "debugger_used_rate", "markdown_stripped_rate",
            "total_time_mean_s",
            "total_power_mean_wh",          # ← AJOUTÉ
            # Phase 6 : qualité
            "pylint_before_mean", "pylint_after_mean", "pylint_delta_mean",
            "quality_regressions", "quality_improvements",
            "complexity_introduced", "n_quality_measured",
        }
        assert "runs" not in d

    def test_to_dict_include_runs(self):
        cell = CellSummaryAgentic(spec_id="s", task_id="t")
        cell.runs = [
            WorkflowResult(
                task_id="t",
                score=WorkflowScore(success_final=True),
            )
        ]
        cell.finalize()
        d = cell.to_dict(include_runs=True)
        assert "runs" in d
        assert len(d["runs"]) == 1


# ---------------------------------------------------------------------------
# run_benchmark_agentic
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_benchmark_one_spec_one_task():
    fake = FakeLLMFactory()

    with patch(
        "forgecode.benchmarks.agentic.harness.orchestration.build_llm", side_effect=lambda spec: fake()
    ), patch(
        "forgecode.benchmarks.agentic.harness.orchestration.unload_llm"
    ):
        specs = [
            LLMSpec(
                spec_id="test-spec", canonical_id="test-canonical",
                backend="ollama",
                model_id="fake-model",
            )
        ]
        cells = await run_benchmark_agentic(
            specs=specs,
            task_ids=["fibonacci"],
            runs=1,
            warmup=0,
            verbose=False,
        )

    assert len(cells) == 1
    cell = cells[0]
    assert cell.spec_id == "test-spec"
    assert cell.task_id == "fibonacci"
    assert cell.backend == "ollama"
    assert cell.n_runs == 1
    assert cell.pass_rate == 1.0


@pytest.mark.asyncio
async def test_run_benchmark_two_specs():
    fake = FakeLLMFactory()

    with patch(
        "forgecode.benchmarks.agentic.harness.orchestration.build_llm", side_effect=lambda spec: fake()
    ), patch(
        "forgecode.benchmarks.agentic.harness.orchestration.unload_llm"
    ) as mock_unload:
        specs = [
            LLMSpec(spec_id="s1", canonical_id="test-canonical", backend="ollama", model_id="m"),
            LLMSpec(spec_id="s2", canonical_id="test-canonical", backend="ollama", model_id="m"),
        ]
        cells = await run_benchmark_agentic(
            specs=specs,
            task_ids=["fibonacci"],
            runs=1,
            warmup=0,
            verbose=False,
        )

    assert len(cells) == 2
    assert cells[0].spec_id == "s1"
    assert cells[1].spec_id == "s2"
    # unload appelé 2 fois (une par spec)
    assert mock_unload.call_count == 2


@pytest.mark.asyncio
async def test_run_benchmark_build_failure_continues():
    """Si build_llm échoue sur une spec, les suivantes sont tentées."""

    def _build(spec):
        if spec.spec_id == "broken":
            raise RuntimeError("boom")
        from forgecode.models.core import CompletionRequest, CompletionResponse, LLMConfig

        class _Ok:
            def __init__(self):
                self.config = LLMConfig(model_name="fake")
                self._responses = ["plan", GOOD_CODE, GOOD_TESTS, GOOD_REVIEW]
                self._idx = 0

            async def complete(self, request: CompletionRequest):
                text = self._responses[self._idx % len(self._responses)]
                self._idx += 1
                return CompletionResponse(text=text)

        return _Ok()

    with patch("forgecode.benchmarks.agentic.harness.orchestration.build_llm", side_effect=_build), \
         patch("forgecode.benchmarks.agentic.harness.orchestration.unload_llm"):
        specs = [
            LLMSpec(spec_id="broken", canonical_id="test-canonical", backend="ollama", model_id="m"),
            LLMSpec(spec_id="ok", canonical_id="test-canonical", backend="ollama", model_id="m"),
        ]
        cells = await run_benchmark_agentic(
            specs=specs,
            task_ids=["fibonacci"],
            runs=1,
            warmup=0,
            verbose=False,
        )

    # La spec cassée est sautée, la valide passe
    assert len(cells) == 1
    assert cells[0].spec_id == "ok"


@pytest.mark.asyncio
async def test_run_benchmark_warmup_not_measured():
    fake = FakeLLMFactory()

    with patch(
        "forgecode.benchmarks.agentic.harness.orchestration.build_llm", side_effect=lambda spec: fake()
    ), patch(
        "forgecode.benchmarks.agentic.harness.orchestration.unload_llm"
    ):
        specs = [LLMSpec(spec_id="s", canonical_id="test-canonical", backend="ollama", model_id="m")]
        cells = await run_benchmark_agentic(
            specs=specs,
            task_ids=["fibonacci"],
            runs=1,
            warmup=2,
            verbose=False,
        )

    # 1 run mesuré, les 2 warmups ne sont pas dans runs
    assert len(cells) == 1
    assert cells[0].n_runs == 1


# ---------------------------------------------------------------------------
# MODE ORCH
# ---------------------------------------------------------------------------


from pathlib import Path
from unittest.mock import patch

from forgecode.benchmarks.agentic.harness import run_benchmark_orch
from forgecode.benchmarks.agentic.orch_spec import OrchSpec


@pytest.mark.asyncio
async def test_run_benchmark_orch_one_spec(tmp_path: Path):
    """Mode orch : 1 spec × 1 tâche × 1 run."""
    from tests.benchmarks.agentic.conftest import FakeOrchestrator

    workspace = tmp_path / "workspace"
    fake = FakeOrchestrator(workspace_root=workspace)

    with patch(
        "forgecode.benchmarks.agentic.harness.orchestration.build_orchestrator",
        return_value=fake,
    ):
        specs = [
            OrchSpec(
                spec_id="orch::test.json",
                models_config_path=Path("config/models.json"),
            )
        ]
        cells = await run_benchmark_orch(
            orch_specs=specs,
            task_ids=["fibonacci"],
            runs=1,
            warmup=0,
            verbose=False,
            workspace_root=workspace,
        )

    assert len(cells) == 1
    cell = cells[0]
    assert cell.spec_id == "orch::test.json"
    assert cell.task_id == "fibonacci"
    assert cell.backend == "orch"
    assert cell.device == "multi"
    assert cell.n_runs == 1


@pytest.mark.asyncio
async def test_run_benchmark_orch_handles_failure(tmp_path: Path):
    """Mode orch : l'orchestrateur échoue → cellule avec erreur."""
    from tests.benchmarks.agentic.conftest import FakeOrchestrator

    workspace = tmp_path / "workspace"
    fake = FakeOrchestrator(
        workspace_root=workspace, should_fail=True
    )

    with patch(
        "forgecode.benchmarks.agentic.harness.orchestration.build_orchestrator",
        return_value=fake,
    ):
        specs = [
            OrchSpec(
                spec_id="orch::test.json",
                models_config_path=Path("config/models.json"),
            )
        ]
        cells = await run_benchmark_orch(
            orch_specs=specs,
            task_ids=["fibonacci"],
            runs=1,
            warmup=0,
            verbose=False,
            workspace_root=workspace,
        )

    assert len(cells) == 1
    assert cells[0].n_errors == 1
