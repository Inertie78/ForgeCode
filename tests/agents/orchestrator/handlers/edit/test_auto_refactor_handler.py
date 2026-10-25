# tests/agents/orchestrator/handlers/edit/test_auto_refactor_handler.py

"""Tests du handler AutoRefactorHandler."""

# pylint: disable=redefined-outer-name  # fixtures pytest

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from forgecode.agents.orchestrator.handlers.edit.tools.auto_refactor import (
    AutoRefactorHandler,
)
from forgecode.agents.orchestrator.patch_pipeline.quality_gate import (
    QualityGateResult,
)
from forgecode.tools.base_tool import ToolResult


# ============================================================================
# HELPERS
# ============================================================================


def _fake_sandbox(tmp_path: Path):
    class _Sandbox:
        root = tmp_path

        def resolve(self, path: str) -> Path:
            return (tmp_path / path).resolve()

    return _Sandbox()


def _make_orch(tmp_path: Path, tools: Any = None):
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


class _ToolRegistry:
    def __init__(self, tools: dict) -> None:
        self._tools = tools

    def get(self, name: str) -> Any:
        if name not in self._tools:
            raise KeyError(name)
        return self._tools[name]


def _fake_tool_result(
    output: str | None,
    changed: bool = True,
    success: bool = True,
    error: str | None = None,
) -> ToolResult:
    return ToolResult(
        success=success,
        output=output,
        error=error,
        metadata={
            "changed": changed,
            "split_count": 1 if changed else 0,
            "skipped_count": 0,
        },
    )


def _fake_tool(result: ToolResult):
    tool = MagicMock()
    tool.run = AsyncMock(return_value=result)
    return tool


# ============================================================================
# VALIDATION
# ============================================================================


class TestValidation:
    @pytest.mark.asyncio
    async def test_missing_path(self, tmp_path: Path):
        tools = _ToolRegistry({"auto_refactor": _fake_tool(_fake_tool_result(None))})
        orch = _make_orch(tmp_path, tools=tools)
        handler = AutoRefactorHandler()

        result = await handler.run(
            orch=orch, step={"max_rank": "B"}, meta={},
        )

        # Contrat corrigé : build_error inclut maintenant "success": false.
        # Avant le fix, l'absence de "success" faisait que data.get("success")
        # renvoyait None au lieu de False — bug silencieux pour les consommateurs.
        assert '"success": false' in result.lower()
        assert "missing 'path'" in result.lower()
        assert "missing" in result.lower()


# ============================================================================
# NO CHANGE
# ============================================================================


class TestNoChange:
    @pytest.mark.asyncio
    async def test_no_write_when_unchanged(self, tmp_path: Path):
        """changed=False → pas d'écriture, pas de quality gate."""
        target = tmp_path / "a.py"
        target.write_text("# original\n")

        tool_result = _fake_tool_result(output="# original\n", changed=False)
        tools = _ToolRegistry({"auto_refactor": _fake_tool(tool_result)})
        orch = _make_orch(tmp_path, tools=tools)
        handler = AutoRefactorHandler()

        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".auto_refactor.get_quality_config"
        ) as mock_cfg:
            mock_cfg.return_value = MagicMock(enabled=True, strict=True)

            with patch(
                "forgecode.agents.orchestrator.patch_pipeline"
                ".quality_gate.run_quality_gate",
                new=AsyncMock(),
            ) as mock_gate:
                result = await handler.run(
                    orch=orch,
                    step={"path": "a.py", "max_rank": "B"},
                    meta={},
                )

        # Fichier inchangé
        assert target.read_text() == "# original\n"
        # Quality gate non appelé
        mock_gate.assert_not_called()
        assert '"success": true' in result.lower()


# ============================================================================
# CHANGE → écriture + gate
# ============================================================================


class TestRefactorApplied:
    @pytest.mark.asyncio
    async def test_write_and_gate_on_change(self, tmp_path: Path):
        """changed=True → écriture + quality gate."""
        target = tmp_path / "a.py"
        target.write_text("# old\n")

        new_content = "# new content\n"
        tool_result = _fake_tool_result(output=new_content, changed=True)
        tools = _ToolRegistry({"auto_refactor": _fake_tool(tool_result)})
        orch = _make_orch(tmp_path, tools=tools)
        handler = AutoRefactorHandler()

        gate_pass = QualityGateResult(passed=True, mode="warn")

        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".auto_refactor.get_quality_config"
        ) as mock_cfg:
            mock_cfg.return_value = MagicMock(enabled=True, strict=False)

            with patch(
                "forgecode.agents.orchestrator.patch_pipeline"
                ".quality_gate.run_quality_gate",
                new=AsyncMock(return_value=gate_pass),
            ) as mock_gate:
                result = await handler.run(
                    orch=orch,
                    step={"path": "a.py", "max_rank": "B"},
                    meta={},
                )

        # Fichier écrit
        assert "new content" in target.read_text()
        # Gate appelé
        mock_gate.assert_called_once()
        assert '"success": true' in result.lower()

    @pytest.mark.asyncio
    async def test_strict_mode_rejects_on_gate_failure(self, tmp_path: Path):
        """Mode strict : gate échoue → erreur."""
        target = tmp_path / "a.py"
        target.write_text("# old\n")

        tool_result = _fake_tool_result(output="# new\n", changed=True)
        tools = _ToolRegistry({"auto_refactor": _fake_tool(tool_result)})
        orch = _make_orch(tmp_path, tools=tools)
        handler = AutoRefactorHandler()

        gate_fail = QualityGateResult(
            passed=False, mode="strict",
            reason="pylint score 9.0 < 10.0",
        )

        with patch(
            "forgecode.agents.orchestrator.handlers.edit.tools"
            ".auto_refactor.get_quality_config"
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
                    step={"path": "a.py", "max_rank": "B"},
                    meta=meta,
                )

        assert "quality_gate_failed" in result
        assert "quality_gate" in meta


# ============================================================================
# TOOL FAILURE
# ============================================================================


class TestToolFailure:
    @pytest.mark.asyncio
    async def test_tool_error_propagated(self, tmp_path: Path):
        target = tmp_path / "a.py"
        target.write_text("# old\n")

        tool_result = ToolResult(
            success=False,
            output=None,
            error="Invalid Python source",
        )
        tools = _ToolRegistry({"auto_refactor": _fake_tool(tool_result)})
        orch = _make_orch(tmp_path, tools=tools)
        handler = AutoRefactorHandler()

        result = await handler.run(
            orch=orch,
            step={"path": "a.py", "max_rank": "B"},
            meta={},
        )

        assert "Invalid Python source" in result
        # Fichier non modifié
        assert target.read_text() == "# old\n"
