# tests/agents/orchestrator/handlers/edit/test_extract_to_file_quality.py

"""Tests du quality gate dans ExtractToFileHandler."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from typing import Any

from forgecode.agents.orchestrator.handlers.edit.tools.extract_to_file import (
    ExtractToFileHandler,
)
from forgecode.agents.orchestrator.patch_pipeline.quality_gate import (
    QualityGateResult,
)


# ============================================================================
# HELPERS
# ============================================================================


def _fake_sandbox(tmp_path: Path):
    """Sandbox minimale."""

    class _Sandbox:
        root = tmp_path

        def resolve(self, path: str) -> Path:
            return (tmp_path / path).resolve()

    return _Sandbox()


def _make_orch(tmp_path: Path, tools: Any = None):
    """
    Orchestrateur factice.

    Args:
        tmp_path: sandbox racine
        tools: peut être un _ToolRegistry, un dict, ou None
    """
    sandbox = _fake_sandbox(tmp_path)
    resolved_tools = tools if tools is not None else {}

    class _Orch:
        def __init__(self) -> None:
            self.sandbox = sandbox
            self._tools = resolved_tools

        @property
        def tools(self) -> Any:
            return self._tools

    return _Orch()


def _fake_tool(content: str):
    """Tool extract_to_file factice qui retourne un contenu."""
    tool = MagicMock()
    result = MagicMock()
    result.success = True
    result.output = content
    tool.run = AsyncMock(return_value=result)
    return tool


class _ToolRegistry:
    """Registry minimal compatible avec .get(name)."""

    def __init__(self, tools: dict) -> None:
        self._tools = tools

    def get(self, name: str) -> Any:
        if name not in self._tools:
            raise KeyError(name)
        return self._tools[name]


# ============================================================================
# MODE OFF
# ============================================================================


class TestModeOff:
    @pytest.mark.asyncio
    async def test_skips_gate_in_off_mode(self, tmp_path: Path):
        tools = _ToolRegistry({"extract_to_file": _fake_tool("x = 1\n")})
        orch = _make_orch(tmp_path, tools=tools)
        handler = ExtractToFileHandler()

        # config off
        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".extract_to_file.get_quality_config"
        ) as mock_cfg:
            mock_cfg.return_value = MagicMock(enabled=False, strict=False)

            with patch(
                "forgecode.agents.orchestrator.patch_pipeline"
                ".quality_gate.run_quality_gate",
                new=AsyncMock(),
            ) as mock_gate:
                result = await handler.run(
                    orch=orch,
                    step={
                        "source": "monolith.py",
                        "target": "models.py",
                        "instructions": "extract",
                    },
                    meta={},
                )

        assert "success" in result
        mock_gate.assert_not_called()


# ============================================================================
# MODE WARN
# ============================================================================


class TestModeWarn:
    @pytest.mark.asyncio
    async def test_warn_mode_logs_but_accepts(self, tmp_path: Path):
        tools = _ToolRegistry({"extract_to_file": _fake_tool("x = 1\n")})
        orch = _make_orch(tmp_path, tools=tools)
        handler = ExtractToFileHandler()

        gate_fail = QualityGateResult(
            passed=False,
            mode="warn",
            reason="pylint score 8.5 < 10.0",
        )

        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".extract_to_file.get_quality_config"
        ) as mock_cfg:
            mock_cfg.return_value = MagicMock(enabled=True, strict=False)

            with patch(
                "forgecode.agents.orchestrator.patch_pipeline"
                ".quality_gate.run_quality_gate",
                new=AsyncMock(return_value=gate_fail),
            ):
                meta: dict = {}
                result = await handler.run(
                    orch=orch,
                    step={
                        "source": "monolith.py",
                        "target": "models.py",
                        "instructions": "extract",
                    },
                    meta=meta,
                )

        # En warn : succès
        assert '"success": true' in result.lower()
        # Le résultat du gate est dans meta
        assert "quality_gate" in meta
        assert meta["quality_gate"]["passed"] is False


# ============================================================================
# MODE STRICT
# ============================================================================


class TestModeStrict:
    @pytest.mark.asyncio
    async def test_strict_mode_rejects_on_failure(self, tmp_path: Path):
        tools = _ToolRegistry({"extract_to_file": _fake_tool("x = 1\n")})
        orch = _make_orch(tmp_path, tools=tools)
        handler = ExtractToFileHandler()

        gate_fail = QualityGateResult(
            passed=False,
            mode="strict",
            reason="pylint score 8.5 < 10.0",
        )

        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".extract_to_file.get_quality_config"
        ) as mock_cfg:
            mock_cfg.return_value = MagicMock(enabled=True, strict=True)

            with patch(
                "forgecode.agents.orchestrator.patch_pipeline"
                ".quality_gate.run_quality_gate",
                new=AsyncMock(return_value=gate_fail),
            ):
                meta: dict = {}
                result = await handler.run(
                    orch=orch,
                    step={
                        "source": "monolith.py",
                        "target": "models.py",
                        "instructions": "extract",
                    },
                    meta=meta,
                )

        # En strict : échec (format build_error : {"error": ..., "error_type": ...})
        assert "quality_gate_failed" in result
        assert "Quality gate failed" in result
        assert "quality_gate" in meta
        assert meta["quality_gate"]["passed"] is False

    @pytest.mark.asyncio
    async def test_strict_mode_accepts_on_pass(self, tmp_path: Path):
        tools = _ToolRegistry({"extract_to_file": _fake_tool("x = 1\n")})
        orch = _make_orch(tmp_path, tools=tools)
        handler = ExtractToFileHandler()

        gate_pass = QualityGateResult(passed=True, mode="strict")

        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".extract_to_file.get_quality_config"
        ) as mock_cfg:
            mock_cfg.return_value = MagicMock(enabled=True, strict=True)

            with patch(
                "forgecode.agents.orchestrator.patch_pipeline"
                ".quality_gate.run_quality_gate",
                new=AsyncMock(return_value=gate_pass),
            ):
                meta: dict = {}
                result = await handler.run(
                    orch=orch,
                    step={
                        "source": "monolith.py",
                        "target": "models.py",
                        "instructions": "extract",
                    },
                    meta=meta,
                )

        assert '"success": true' in result.lower()


# ============================================================================
# ROBUSTESSE
# ============================================================================


class TestRobustness:
    @pytest.mark.asyncio
    async def test_gate_crash_does_not_block(self, tmp_path: Path):
        """Un crash du gate ne doit pas bloquer l'extraction."""
        tools = _ToolRegistry({"extract_to_file": _fake_tool("x = 1\n")})
        orch = _make_orch(tmp_path, tools=tools)
        handler = ExtractToFileHandler()

        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".extract_to_file.get_quality_config"
        ) as mock_cfg:
            mock_cfg.return_value = MagicMock(enabled=True, strict=True)

            with patch(
                "forgecode.agents.orchestrator.patch_pipeline"
                ".quality_gate.run_quality_gate",
                new=AsyncMock(side_effect=RuntimeError("boom")),
            ):
                result = await handler.run(
                    orch=orch,
                    step={
                        "source": "monolith.py",
                        "target": "models.py",
                        "instructions": "extract",
                    },
                    meta={},
                )

        # Le crash est attrapé, l'extraction réussit
        assert '"success": true' in result.lower()
