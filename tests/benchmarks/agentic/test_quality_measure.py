# tests/benchmarks/agentic/test_quality_measure.py

"""Tests pour workflow_orch.quality_measure (#31-bis)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.benchmarks.agentic.workflow_orch.quality_measure import (
    _max_rank,
    build_quality_metrics,
    list_quality_files,
    measure_quality,
)


# ============================================================================
# list_quality_files — RÉTROCOMPAT STRICTE
# ============================================================================


class TestListQualityFiles:
    def test_uses_expected_quality_files(self):
        task = {
            "expected": {
                "quality": {"files": ["models.py", "utils.py"]},
            },
        }
        assert list_quality_files(task) == ["models.py", "utils.py"]

    def test_returns_empty_without_expected_quality(self):
        """Rétrocompat : pas de expected.quality → []."""
        task = {"initial_files": {"solution.py": "..."}}
        assert list_quality_files(task) == []

    def test_returns_empty_with_empty_files(self):
        task = {"expected": {"quality": {"files": []}}}
        assert list_quality_files(task) == []

    def test_returns_empty_when_quality_not_dict(self):
        task = {"expected": {"quality": "not a dict"}}
        assert list_quality_files(task) == []

    def test_returns_empty_when_expected_not_dict(self):
        task = {"expected": "not a dict"}
        assert list_quality_files(task) == []

    def test_filters_falsy_entries(self):
        task = {
            "expected": {
                "quality": {"files": ["a.py", "", None, "b.py"]},
            },
        }
        assert list_quality_files(task) == ["a.py", "b.py"]


# ============================================================================
# _max_rank — AGRÉGATION XENON
# ============================================================================


class TestMaxRank:
    def test_picks_worst(self):
        assert _max_rank(["A", "C", "B"]) == "C"

    def test_picks_f_when_present(self):
        assert _max_rank(["A", "F", "B"]) == "F"

    def test_empty_returns_none(self):
        assert _max_rank([]) is None

    def test_filters_invalid(self):
        assert _max_rank(["A", "Z", "B"]) == "B"

    def test_all_invalid_returns_none(self):
        assert _max_rank(["X", "Y", "Z"]) is None


# ============================================================================
# build_quality_metrics
# ============================================================================


class TestBuildQualityMetrics:
    def test_returns_none_when_all_none(self):
        assert build_quality_metrics((None, None), (None, None)) is None

    def test_builds_metrics_with_data(self):
        result = build_quality_metrics((8.0, "C"), (10.0, "B"))
        assert result is not None
        assert result["pylint_before"] == 8.0
        assert result["pylint_after"] == 10.0
        assert result["xenon_rank_before"] == "C"
        assert result["xenon_rank_after"] == "B"
        assert result["pylint_delta"] == 2.0
        assert result["improved"] is True
        assert result["score"] == 1.0

    def test_partial_data_before_only(self):
        result = build_quality_metrics((8.0, None), (None, None))
        assert result is not None
        assert result["pylint_before"] == 8.0
        assert result["pylint_after"] is None
        assert result["pylint_delta"] is None

    def test_partial_data_after_only(self):
        result = build_quality_metrics((None, None), (10.0, "B"))
        assert result is not None
        assert result["pylint_after"] == 10.0
        assert result["score"] == 1.0


# ============================================================================
# measure_quality
# ============================================================================


def _make_tools(pylint_score=None, xenon_rank=None):
    """Construit un mock de tools avec run_pylint/run_xenon."""
    tools = MagicMock()

    pylint_tool = None
    if pylint_score is not None:
        pylint_tool = MagicMock()
        result = MagicMock()
        result.success = True
        result.output = {"score": pylint_score}
        pylint_tool.run = AsyncMock(return_value=result)

    xenon_tool = None
    if xenon_rank is not None:
        xenon_tool = MagicMock()
        result = MagicMock()
        result.success = True
        result.output = {"max_rank": xenon_rank}
        xenon_tool.run = AsyncMock(return_value=result)

    def _getter(name):
        if name == "run_pylint":
            return pylint_tool
        if name == "run_xenon":
            return xenon_tool
        return None

    tools.get = _getter
    return tools


class TestMeasureQuality:
    @pytest.mark.asyncio
    async def test_returns_none_when_empty_files(self, tmp_path):
        tools = _make_tools()
        result = await measure_quality(tools, tmp_path, [])
        assert result == (None, None)

    @pytest.mark.asyncio
    async def test_returns_none_when_no_files_exist(self, tmp_path):
        tools = _make_tools(pylint_score=10.0, xenon_rank="A")
        result = await measure_quality(tools, tmp_path, ["missing.py"])
        assert result == (None, None)

    @pytest.mark.asyncio
    async def test_measures_single_file(self, tmp_path):
        (tmp_path / "models.py").write_text("x = 1\n")
        tools = _make_tools(pylint_score=9.5, xenon_rank="B")
        result = await measure_quality(tools, tmp_path, ["models.py"])
        assert result == (9.5, "B")

    @pytest.mark.asyncio
    async def test_measures_multiple_files_aggregates(self, tmp_path):
        (tmp_path / "a.py").write_text("x = 1\n")
        (tmp_path / "b.py").write_text("y = 2\n")

        # Mock qui retourne des scores différents par fichier
        tools = MagicMock()
        pylint_tool = MagicMock()
        xenon_tool = MagicMock()

        async def pylint_run(path):
            m = MagicMock()
            m.success = True
            m.output = {"score": 8.0 if path == "a.py" else 10.0}
            return m

        async def xenon_run(path):
            m = MagicMock()
            m.success = True
            m.output = {"max_rank": "C" if path == "a.py" else "A"}
            return m

        pylint_tool.run = pylint_run
        xenon_tool.run = xenon_run
        tools.get = lambda n: {
            "run_pylint": pylint_tool, "run_xenon": xenon_tool,
        }.get(n)

        pylint_avg, xenon_max = await measure_quality(
            tools, tmp_path, ["a.py", "b.py"],
        )
        assert pylint_avg == 9.0  # (8+10)/2
        assert xenon_max == "C"   # worst of C, A

    @pytest.mark.asyncio
    async def test_ignores_non_py_files(self, tmp_path):
        (tmp_path / "readme.md").write_text("hello\n")
        tools = _make_tools(pylint_score=10.0, xenon_rank="A")
        result = await measure_quality(tools, tmp_path, ["readme.md"])
        assert result == (None, None)

    @pytest.mark.asyncio
    async def test_handles_pylint_crash(self, tmp_path):
        (tmp_path / "a.py").write_text("x = 1\n")

        tools = MagicMock()
        pylint_tool = MagicMock()
        pylint_tool.run = AsyncMock(side_effect=RuntimeError("boom"))
        xenon_tool = MagicMock()
        result = MagicMock()
        result.success = True
        result.output = {"max_rank": "B"}
        xenon_tool.run = AsyncMock(return_value=result)
        tools.get = lambda n: {
            "run_pylint": pylint_tool, "run_xenon": xenon_tool,
        }.get(n)

        pylint_avg, xenon_max = await measure_quality(
            tools, tmp_path, ["a.py"],
        )
        assert pylint_avg is None   # crash → None
        assert xenon_max == "B"     # xenon OK

    @pytest.mark.asyncio
    async def test_handles_missing_tools(self, tmp_path):
        (tmp_path / "a.py").write_text("x = 1\n")
        tools = MagicMock()
        tools.get = lambda n: None
        result = await measure_quality(tools, tmp_path, ["a.py"])
        assert result == (None, None)
