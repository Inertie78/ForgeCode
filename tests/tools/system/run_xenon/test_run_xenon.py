# tests/tools/system/run_xenon/test_run_xenon.py

"""Tests unitaires du tool run_xenon."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from forgecode.tools.base_tool import ToolResult
from forgecode.tools.system.run_xenon import RunXenonTool
from forgecode.tools.system.run_xenon.args import RunXenonArgs
from forgecode.tools.system.run_xenon.result import (
    RANK_ORDER,
    build_result,
    compute_max_rank,
    find_blocks_above,
    flatten_blocks,
    parse_radon_output,
)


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
    """RunXenonTool avec sandbox injectée."""

    class _Ctx:
        sandbox = fake_sandbox
        registry = None
        workspace_root = None

    return RunXenonTool(context=_Ctx())  # type: ignore[arg-type]


def _make_radon_json(files: dict[str, list[dict]]) -> str:
    """Helper : sérialise un dict au format radon cc --json."""
    return json.dumps(files)


# ============================================================================
# ARGS
# ============================================================================


class TestArgs:
    def test_defaults(self):
        args = RunXenonArgs()
        assert args.path == "."
        assert args.max_absolute == "B"
        assert args.max_modules == "B"
        assert args.timeout == 60
        assert args.max_output == 8000

    def test_rank_pattern_rejects_invalid(self):
        with pytest.raises(Exception):
            RunXenonArgs(max_absolute="Z")
        with pytest.raises(Exception):
            RunXenonArgs(max_absolute="BB")
        with pytest.raises(Exception):
            RunXenonArgs(max_absolute="b")  # minuscule refusée

    def test_rank_pattern_accepts_all_valid(self):
        for rank in "ABCDEF":
            args = RunXenonArgs(max_absolute=rank)
            assert args.max_absolute == rank

    def test_timeout_bounds(self):
        with pytest.raises(Exception):
            RunXenonArgs(timeout=0)
        with pytest.raises(Exception):
            RunXenonArgs(timeout=301)


# ============================================================================
# PARSING
# ============================================================================


class TestParsing:
    def test_parse_valid(self):
        raw = _make_radon_json(
            {"foo.py": [{"rank": "A", "complexity": 3, "name": "f"}]}
        )
        data = parse_radon_output(raw)
        assert "foo.py" in data
        assert len(data["foo.py"]) == 1

    def test_parse_empty(self):
        assert parse_radon_output("") == {}
        assert parse_radon_output("   ") == {}

    def test_parse_invalid_json(self):
        assert parse_radon_output("not json") == {}

    def test_parse_non_dict(self):
        assert parse_radon_output("[1, 2, 3]") == {}

    def test_parse_skips_non_list_values(self):
        raw = json.dumps({"foo.py": "not a list", "bar.py": []})
        data = parse_radon_output(raw)
        assert "foo.py" not in data
        assert "bar.py" in data


# ============================================================================
# FLATTEN
# ============================================================================


class TestFlatten:
    def test_flatten_injects_path(self):
        data = {
            "a.py": [{"name": "f", "rank": "A"}],
            "b.py": [{"name": "g", "rank": "B"}],
        }
        flat = flatten_blocks(data)
        assert len(flat) == 2
        assert flat[0]["path"] == "a.py"
        assert flat[1]["path"] == "b.py"


# ============================================================================
# MAX RANK
# ============================================================================


class TestMaxRank:
    def test_empty_returns_a(self):
        assert compute_max_rank([]) == "A"

    def test_single_block(self):
        assert compute_max_rank([{"rank": "C"}]) == "C"

    def test_highest_wins(self):
        blocks = [{"rank": "A"}, {"rank": "C"}, {"rank": "B"}]
        assert compute_max_rank(blocks) == "C"

    def test_ignores_unknown_rank(self):
        blocks = [{"rank": "A"}, {"rank": "Z"}, {"rank": "B"}]
        assert compute_max_rank(blocks) == "B"


# ============================================================================
# BLOCKS ABOVE
# ============================================================================


class TestBlocksAbove:
    def test_none_above_when_all_below(self):
        blocks = [{"rank": "A"}, {"rank": "B"}]
        assert find_blocks_above(blocks, "B") == []

    def test_strictly_above(self):
        blocks = [{"rank": "B"}, {"rank": "C"}, {"rank": "D"}]
        above = find_blocks_above(blocks, "B")
        assert len(above) == 2
        ranks = {b["rank"] for b in above}
        assert ranks == {"C", "D"}

    def test_above_contains_metadata(self):
        blocks = [
            {
                "rank": "C",
                "name": "complex_fn",
                "complexity": 15,
                "lineno": 42,
                "type": "function",
                "path": "foo.py",
            }
        ]
        above = find_blocks_above(blocks, "B")
        assert above[0]["name"] == "complex_fn"
        assert above[0]["complexity"] == 15
        assert above[0]["lineno"] == 42
        assert above[0]["path"] == "foo.py"


# ============================================================================
# BUILD RESULT
# ============================================================================


class TestBuildResult:
    def test_success_when_all_below_b(self):
        raw = _make_radon_json(
            {
                "foo.py": [
                    {"rank": "A", "complexity": 3, "name": "f", "lineno": 1},
                    {"rank": "B", "complexity": 8, "name": "g", "lineno": 10},
                ]
            }
        )
        result = build_result(
            returncode=0,
            stdout=raw,
            stderr="",
            truncated=False,
            timeout=60,
            cwd="/tmp",
            path=".",
            max_absolute="B",
            max_modules="B",
        )
        assert result.success is True
        assert result.output["max_rank"] == "B"
        assert result.output["blocks_above_b"] == []
        assert result.error is None

    def test_failure_when_block_above_b(self):
        raw = _make_radon_json(
            {
                "foo.py": [
                    {"rank": "C", "complexity": 15, "name": "bad", "lineno": 42}
                ]
            }
        )
        result = build_result(
            returncode=0,
            stdout=raw,
            stderr="",
            truncated=False,
            timeout=60,
            cwd="/tmp",
            path=".",
            max_absolute="B",
            max_modules="B",
        )
        assert result.success is False
        assert result.output["max_rank"] == "C"
        assert len(result.output["blocks_above_b"]) == 1
        assert result.error is not None
        assert "bad" in result.error
        assert "C" in result.error

    def test_empty_output_is_success(self):
        """radon n'a rien trouvé → success=True, pas de complexité."""
        result = build_result(
            returncode=0,
            stdout="{}",
            stderr="",
            truncated=False,
            timeout=60,
            cwd="/tmp",
            path=".",
            max_absolute="B",
            max_modules="B",
        )
        assert result.success is True
        assert result.output["max_rank"] == "A"
        assert result.output["blocks_above_b"] == []
        assert result.metadata["empty"] is True

    def test_custom_threshold_a(self):
        """Seuil A : un bloc B est déjà trop complexe."""
        raw = _make_radon_json(
            {"foo.py": [{"rank": "B", "complexity": 8, "name": "f"}]}
        )
        result = build_result(
            returncode=0,
            stdout=raw,
            stderr="",
            truncated=False,
            timeout=60,
            cwd="/tmp",
            path=".",
            max_absolute="A",
            max_modules="A",
        )
        assert result.success is False
        assert len(result.output["blocks_above_b"]) == 1


# ============================================================================
# TOOL — INTÉGRATION
# ============================================================================


class TestToolIntegration:
    @pytest.mark.asyncio
    async def test_sandbox_missing(self):
        tool = RunXenonTool(context=None)
        result = await tool.run(path=".")
        assert result.success is False
        assert result.error is not None
        assert "sandbox" in result.error.lower()

    @pytest.mark.asyncio
    async def test_invalid_args(self, tool_with_sandbox):
        result = await tool_with_sandbox.run(max_absolute="Z")
        assert result.success is False
        assert result.error is not None
        assert "Invalid arguments" in result.error

    @pytest.mark.asyncio
    async def test_path_not_exists(self, tool_with_sandbox):
        result = await tool_with_sandbox.run(path="missing.py")
        assert result.success is False
        assert result.error is not None
        assert "does not exist" in result.error

    @pytest.mark.asyncio
    async def test_success(self, tool_with_sandbox, tmp_path):
        (tmp_path / "foo.py").write_text("x = 1\n")

        raw = _make_radon_json(
            {"foo.py": [{"rank": "A", "complexity": 1, "name": "f"}]}
        )

        with patch(
            "forgecode.tools.system.run_xenon.tool.execute_radon",
            new=AsyncMock(return_value=(raw, "", 0)),
        ):
            result = await tool_with_sandbox.run(path="foo.py")

        assert result.success is True
        assert result.output["max_rank"] == "A"

    @pytest.mark.asyncio
    async def test_execution_error_propagated(
        self, tool_with_sandbox, tmp_path
    ):
        (tmp_path / "foo.py").write_text("x = 1\n")

        with patch(
            "forgecode.tools.system.run_xenon.tool.execute_radon",
            new=AsyncMock(
                return_value=ToolResult(
                    success=False,
                    output=None,
                    error="radon is not installed",
                )
            ),
        ):
            result = await tool_with_sandbox.run(path="foo.py")

        assert result.success is False
        assert result.error is not None
        assert "not installed" in result.error


# ============================================================================
# SANITY : RANK_ORDER
# ============================================================================


class TestRankOrder:
    def test_strictly_increasing(self):
        assert RANK_ORDER["A"] < RANK_ORDER["B"] < RANK_ORDER["C"]
        assert RANK_ORDER["C"] < RANK_ORDER["D"] < RANK_ORDER["E"]
        assert RANK_ORDER["E"] < RANK_ORDER["F"]
