# tests/tools/system/run_pylint/test_run_pylint.py

"""Tests unitaires du tool run_pylint."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
import json

from forgecode.tools.base_tool import ToolResult
from forgecode.tools.system.run_pylint import RunPylintTool
from forgecode.tools.system.run_pylint.args import RunPylintArgs
from forgecode.tools.system.run_pylint.result import (
    build_result,
    parse_json2,
)

# pylint: disable=redefined-outer-name  # fixtures pytest
# pylint: disable=no-member  # Pydantic FieldInfo inféré à tort pour .error

# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
def fake_sandbox(tmp_path: Path):
    """Sandbox minimale qui résout vers tmp_path."""

    class _Sandbox:
        root = tmp_path

        def resolve(self, path: str) -> Path:
            return (tmp_path / path).resolve()

    return _Sandbox()


@pytest.fixture
def tool_with_sandbox(fake_sandbox):
    """RunPylintTool avec sandbox injectée."""

    class _Ctx:
        sandbox = fake_sandbox
        registry = None
        workspace_root = None

    return RunPylintTool(context=_Ctx())  # type: ignore[arg-type]

# ============================================================================
# ARGS
# ============================================================================


class TestArgs:
    def test_defaults(self):
        args = RunPylintArgs()
        assert args.path == "."
        assert args.timeout == 60
        assert args.fail_under == 10.0
        assert args.max_output == 8000

    def test_fail_under_bounds(self):
        with pytest.raises(Exception):
            RunPylintArgs(fail_under=11.0)
        with pytest.raises(Exception):
            RunPylintArgs(fail_under=-0.1)


# ============================================================================
# PARSING
# ============================================================================


class TestParsing:
    """Tests du parsing json2."""

    def test_parse_valid_full(self):
        stdout = json.dumps({
            "messages": [
                {"type": "convention", "symbol": "C0116", "line": 1}
            ],
            "statistics": {
                "messageTypeCount": {"convention": 1},
                "modulesLinted": 1,
                "score": 9.5,
            },
        })
        messages, score = parse_json2(stdout)
        assert len(messages) == 1
        assert messages[0]["type"] == "convention"
        assert score == 9.5

    def test_parse_empty_string(self):
        messages, score = parse_json2("")
        assert messages == []
        assert score is None

    def test_parse_whitespace(self):
        messages, score = parse_json2("   \n  ")
        assert messages == []
        assert score is None

    def test_parse_invalid_json(self):
        messages, score = parse_json2("not json")
        assert messages == []
        assert score is None

    def test_parse_non_dict(self):
        messages, score = parse_json2("[1, 2, 3]")
        assert messages == []
        assert score is None

    def test_parse_missing_statistics(self):
        stdout = json.dumps({"messages": []})
        messages, score = parse_json2(stdout)
        assert messages == []
        assert score is None

    def test_parse_score_integer(self):
        stdout = json.dumps({
            "messages": [],
            "statistics": {"score": 10},
        })
        _, score = parse_json2(stdout)
        assert score == 10.0
        assert isinstance(score, float)

# ============================================================================
# BUILD RESULT
# ============================================================================


class TestBuildResult:
    def test_success_score_10(self):
        stdout = json.dumps({
            "messages": [{"type": "convention"}],
            "statistics": {"score": 10.0},
        })
        result = build_result(
            returncode=0,
            stdout=stdout,
            stderr="",
            truncated=False,
            timeout=60,
            cwd="/tmp",
            path=".",
            fail_under=10.0,
        )
        assert result.success is True
        assert result.output["score"] == 10.0

    def test_failure_score_below_threshold(self):
        stdout = json.dumps({
            "messages": [{"type": "warning", "symbol": "W0611"}],
            "statistics": {"score": 8.50},
        })
        result = build_result(
            returncode=16,
            stdout=stdout,
            stderr="",
            truncated=False,
            timeout=60,
            cwd="/tmp",
            path=".",
            fail_under=10.0,
        )
        assert result.success is False
        assert result.error is not None
        assert "8.50" in result.error
        assert result.output["score"] == 8.50

    def test_fatal_error_no_score(self):
        result = build_result(
            returncode=32,
            stdout="",
            stderr="F0001: No module named foo",
            truncated=False,
            timeout=60,
            cwd="/tmp",
            path=".",
            fail_under=10.0,
        )
        assert result.success is False
        assert result.output["score"] is None
        assert result.error is not None
        assert "fatal" in result.error.lower()


# ============================================================================
# TOOL — INTÉGRATION AVEC SUBPROCESS MOCKÉ
# ============================================================================


class TestToolIntegration:
    @pytest.mark.asyncio
    async def test_sandbox_missing(self):
        tool = RunPylintTool(context=None)
        result = await tool.run(path=".")
        assert result.success is False
        assert result.error is not None
        assert result.error is not None
        assert "sandbox" in result.error.lower()

    @pytest.mark.asyncio
    async def test_invalid_args(self, tool_with_sandbox):
        result = await tool_with_sandbox.run(fail_under=99.0)
        assert result.success is False
        assert "Invalid arguments" in result.error

    @pytest.mark.asyncio
    async def test_path_not_exists(self, tool_with_sandbox, tmp_path):
        result = await tool_with_sandbox.run(path="missing.py")
        assert result.success is False
        assert "does not exist" in result.error

    @pytest.mark.asyncio
    async def test_success(self, tool_with_sandbox, tmp_path):
        (tmp_path / "foo.py").write_text("x = 1\n")

        # Format json2 : score dans statistics.score
        fake_stdout = json.dumps({
            "messages": [],
            "statistics": {"score": 10.0, "modulesLinted": 1},
        })

        with patch(
            "forgecode.tools.system.run_pylint.tool.execute_pylint",
            new=AsyncMock(
                return_value=(fake_stdout, "", 0)
            ),
        ):
            result = await tool_with_sandbox.run(path="foo.py")

        assert result.success is True
        assert result.output["score"] == 10.0

    @pytest.mark.asyncio
    async def test_execution_error_propagated(
        self, tool_with_sandbox, tmp_path
    ):
        (tmp_path / "foo.py").write_text("x = 1\n")

        with patch(
            "forgecode.tools.system.run_pylint.tool.execute_pylint",
            new=AsyncMock(
                return_value=ToolResult(
                    success=False,
                    output=None,
                    error="pylint is not installed",
                )
            ),
        ):
            result = await tool_with_sandbox.run(path="foo.py")

        assert result.success is False
        assert "not installed" in result.error
