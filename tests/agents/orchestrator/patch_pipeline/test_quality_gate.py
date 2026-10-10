# tests/agents/orchestrator/patch_pipeline/test_quality_gate.py

"""Tests unitaires du quality gate."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from forgecode.agents.orchestrator.patch_pipeline.quality_gate import (
    QualityGateResult,
    merge_gate_into_review,
    run_quality_gate,
)
from forgecode.core.quality_config import QualityGateConfig
from forgecode.tools.base_tool import ToolResult


# ============================================================================
# HELPERS
# ============================================================================


def _ok_pylint(score: float = 10.0) -> ToolResult:
    return ToolResult(
        success=True,
        output={"score": score, "messages": [], "stats": {}},
    )


def _fail_pylint(score: float = 8.5) -> ToolResult:
    return ToolResult(
        success=False,
        output={
            "score": score,
            "messages": [
                {"symbol": "too-many-locals", "path": "foo.py", "line": 42},
                {"symbol": "missing-docstring", "path": "bar.py", "line": 12},
            ],
            "stats": {},
        },
        error=f"pylint score {score} < 10.0",
    )


def _ok_xenon() -> ToolResult:
    return ToolResult(
        success=True,
        output={"max_rank": "A", "blocks_above_b": [], "all_blocks": []},
    )


def _fail_xenon() -> ToolResult:
    return ToolResult(
        success=False,
        output={
            "max_rank": "C",
            "blocks_above_b": [
                {"name": "complex_fn", "path": "foo.py",
                 "lineno": 42, "rank": "C", "complexity": 15}
            ],
            "all_blocks": [],
        },
        error="1 bloc > B",
    )


def _ok_tests() -> ToolResult:
    return ToolResult(success=True, output={"summary": {"passed": 5}})


def _fail_tests() -> ToolResult:
    return ToolResult(success=False, output=None, error="2 tests failed")


class _FakeTools:
    """ToolRegistry factice : enregistre les appels et renvoie par nom."""

    def __init__(self, responses: dict[str, ToolResult]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, dict]] = []

    async def execute(self, name: str, **kwargs) -> ToolResult:
        self.calls.append((name, kwargs))
        if name not in self.responses:
            raise RuntimeError(f"Unexpected tool call: {name}")
        return self.responses[name]


# ============================================================================
# MODE OFF
# ============================================================================


class TestModeOff:
    @pytest.mark.asyncio
    async def test_skipped(self):
        tools = _FakeTools({})
        cfg = QualityGateConfig(mode="off")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.skipped is True
        assert result.passed is True
        assert result.mode == "off"
        assert not tools.calls


# ============================================================================
# NO PATHS
# ============================================================================


class TestNoPaths:
    @pytest.mark.asyncio
    async def test_skipped_when_empty(self):
        tools = _FakeTools({})
        cfg = QualityGateConfig(mode="warn")
        result = await run_quality_gate(tools, cfg, [])
        assert result.skipped is True
        assert result.passed is True
        assert not tools.calls


# ============================================================================
# PASSED
# ============================================================================


class TestPassed:
    @pytest.mark.asyncio
    async def test_all_ok(self):
        tools = _FakeTools({
            "run_pylint": _ok_pylint(),
            "run_xenon": _ok_xenon(),
            "run_tests": _ok_tests(),
        })
        cfg = QualityGateConfig(mode="strict")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is True
        assert result.reason is None
        assert len(tools.calls) == 3

    @pytest.mark.asyncio
    async def test_require_tests_false_skips_tests(self):
        tools = _FakeTools({
            "run_pylint": _ok_pylint(),
            "run_xenon": _ok_xenon(),
        })
        cfg = QualityGateConfig(mode="warn", require_tests_pass=False)
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is True
        names = [c[0] for c in tools.calls]
        assert "run_tests" not in names


# ============================================================================
# FAILURES
# ============================================================================


class TestFailures:
    @pytest.mark.asyncio
    async def test_pylint_failure(self):
        tools = _FakeTools({
            "run_pylint": _fail_pylint(),
            "run_xenon": _ok_xenon(),
            "run_tests": _ok_tests(),
        })
        cfg = QualityGateConfig(mode="strict")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is False
        assert result.reason is not None
        assert "pylint score 8.50" in result.reason
        assert "too-many-locals" in result.reason

    @pytest.mark.asyncio
    async def test_xenon_failure(self):
        tools = _FakeTools({
            "run_pylint": _ok_pylint(),
            "run_xenon": _fail_xenon(),
            "run_tests": _ok_tests(),
        })
        cfg = QualityGateConfig(mode="strict")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is False
        assert result.reason is not None
        assert "xenon max rank C" in result.reason
        assert "complex_fn" in result.reason

    @pytest.mark.asyncio
    async def test_tests_failure(self):
        tools = _FakeTools({
            "run_pylint": _ok_pylint(),
            "run_xenon": _ok_xenon(),
            "run_tests": _fail_tests(),
        })
        cfg = QualityGateConfig(mode="strict")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is False
        assert result.reason is not None
        assert "tests failed" in result.reason

    @pytest.mark.asyncio
    async def test_multiple_failures_aggregated(self):
        tools = _FakeTools({
            "run_pylint": _fail_pylint(),
            "run_xenon": _fail_xenon(),
            "run_tests": _ok_tests(),
        })
        cfg = QualityGateConfig(mode="strict")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is False
        assert result.reason is not None
        assert "pylint" in result.reason
        assert "xenon" in result.reason


# ============================================================================
# TOOL CRASH
# ============================================================================


class TestToolCrash:
    @pytest.mark.asyncio
    async def test_exception_is_caught(self):
        class _CrashTools:
            async def execute(self, name, **kwargs):
                raise RuntimeError(f"boom in {name}")

        cfg = QualityGateConfig(mode="warn")
        result = await run_quality_gate(_CrashTools(), cfg, ["foo.py"])
        assert result.passed is False
        assert result.reason is not None
        assert "crashed" in result.reason


# ============================================================================
# MERGE_GATE_INTO_REVIEW
# ============================================================================


class TestMergeGate:
    def test_skipped_returns_review_unchanged(self):
        review = {"approve": True, "issues": []}
        gate = QualityGateResult(passed=True, mode="off", skipped=True)
        cfg = QualityGateConfig(mode="off")
        result = merge_gate_into_review(review, gate, cfg)
        assert result == {"approve": True, "issues": []}

    def test_passed_adds_quality_gate(self):
        review = {"approve": True, "issues": []}
        gate = QualityGateResult(passed=True, mode="warn")
        cfg = QualityGateConfig(mode="warn")
        result = merge_gate_into_review(review, gate, cfg)
        assert result["approve"] is True
        assert "quality_gate" in result
        assert result["quality_gate"]["passed"] is True

    def test_warn_mode_keeps_approve(self):
        review = {"approve": True, "issues": []}
        gate = QualityGateResult(
            passed=False, mode="warn", reason="pylint 8.5 < 10.0",
        )
        cfg = QualityGateConfig(mode="warn")
        result = merge_gate_into_review(review, gate, cfg)
        assert result["approve"] is True
        assert "quality_warnings" in result
        assert "pylint 8.5" in result["quality_warnings"][0]

    def test_strict_mode_forces_reject(self):
        review = {"approve": True, "issues": []}
        gate = QualityGateResult(
            passed=False, mode="strict", reason="pylint 8.5 < 10.0",
        )
        cfg = QualityGateConfig(mode="strict")
        result = merge_gate_into_review(review, gate, cfg)
        assert result["approve"] is False
        assert "quality_warnings" in result
        assert "pylint 8.5" in result["issues"][0]

class TestScoreExtraction:
    """
    Le tool run_pylint doit extraire le score depuis stderr
    du mode texte (pas du mode JSON).
    """

    @pytest.mark.asyncio
    async def test_score_extracted_from_text_mode(self, tmp_path):
        """Le tool lance pylint en json2 et récupère le score."""
        import json
        from pathlib import Path
        from unittest.mock import patch

        from forgecode.tools.system.run_pylint.tool import RunPylintTool

        # Sandbox minimale
        class _Sandbox:
            root = tmp_path

            def resolve(self, path: str) -> Path:
                return (tmp_path / path).resolve()

        class _Ctx:
            sandbox = _Sandbox()
            registry = None
            workspace_root = None

        # Fichier cible (doit exister pour passer la vérif de path)
        (tmp_path / "foo.py").write_text("x = 1\n")

        tool = RunPylintTool(context=_Ctx())  # type: ignore[arg-type]

        # Format json2
        fake_stdout = json.dumps({
            "messages": [],
            "statistics": {"score": 10.0},
        })

        with patch(
            "forgecode.tools.system.run_pylint.tool.execute_pylint",
            new=AsyncMock(return_value=(fake_stdout, "", 0)),
        ):
            result = await tool.run(path="foo.py")

        assert result.success is True
        assert result.output is not None
        assert result.output["score"] == 10.0

class TestNoTestsNotFailure:
    """NO_TESTS ne doit PAS bloquer le gate."""

    @pytest.mark.asyncio
    async def test_no_tests_is_success(self):
        tools = _FakeTools({
            "run_pylint": _ok_pylint(),
            "run_xenon": _ok_xenon(),
            "run_tests": ToolResult(
                success=False,
                output=None,
                error="No tests were collected.",
                metadata={"status": "NO_TESTS"},
            ),
        })
        cfg = QualityGateConfig(mode="strict")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is True
        assert result.reason is None

    @pytest.mark.asyncio
    async def test_real_test_failure_still_fails(self):
        tools = _FakeTools({
            "run_pylint": _ok_pylint(),
            "run_xenon": _ok_xenon(),
            "run_tests": ToolResult(
                success=False,
                output=None,
                error="2 tests failed",
                metadata={"status": "FAILED"},
            ),
        })
        cfg = QualityGateConfig(mode="strict")
        result = await run_quality_gate(tools, cfg, ["foo.py"])
        assert result.passed is False
