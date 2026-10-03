# tests/tools/project/find_symbol/test_tool.py

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.tools.project.find_symbol import FindSymbolTool


# ---------------------------------------------------------------------------
# API publique
# ---------------------------------------------------------------------------


def test_tool_can_be_imported():
    assert FindSymbolTool is not None


def test_tool_has_correct_name():
    assert FindSymbolTool.name == "find_symbol"


def test_tool_has_description():
    assert FindSymbolTool.description


# ---------------------------------------------------------------------------
# run() — cas nominal
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_finds_symbol(tmp_path: Path):
    (tmp_path / "test.py").write_text(
        "def greet(name):\n    return name\n",
        encoding="utf-8",
    )

    tool = FindSymbolTool()
    result = await tool.run(symbol="greet", root=str(tmp_path))

    assert result.success is True
    assert result.output is not None
    assert len(result.output) > 0
    assert result.output[0]["name"] == "greet"
    assert result.metadata["symbol"] == "greet"
    assert result.metadata["matches"] == len(result.output)


@pytest.mark.asyncio
async def test_run_with_symbol_type(tmp_path: Path):
    (tmp_path / "test.py").write_text(
        "def greet():\n    pass\n"
        "class Greeter:\n    pass\n",
        encoding="utf-8",
    )

    tool = FindSymbolTool()
    result = await tool.run(
        symbol="Greeter",
        root=str(tmp_path),
        type="class",
    )

    assert result.success is True
    assert len(result.output) == 1
    assert result.output[0]["type"] == "class"


@pytest.mark.asyncio
async def test_run_with_language_filter(tmp_path: Path):
    (tmp_path / "test.py").write_text(
        "def greet():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "app.js").write_text(
        "function greet() { return 1; }\n",
        encoding="utf-8",
    )

    tool = FindSymbolTool()
    result = await tool.run(
        symbol="greet",
        root=str(tmp_path),
        language="python",
    )

    assert result.success is True
    assert all(r["language"] == "python" for r in result.output)


# ---------------------------------------------------------------------------
# run() — erreurs
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_without_symbol_returns_error(tmp_path: Path):
    tool = FindSymbolTool()
    result = await tool.run(root=str(tmp_path))

    assert result.success is False
    assert result.error == "Symbol name is required"


@pytest.mark.asyncio
async def test_run_with_empty_symbol_returns_error(tmp_path: Path):
    tool = FindSymbolTool()
    result = await tool.run(symbol="", root=str(tmp_path))

    assert result.success is False
    assert result.error == "Symbol name is required"


@pytest.mark.asyncio
async def test_run_with_missing_root_returns_error(tmp_path: Path):
    tool = FindSymbolTool()
    result = await tool.run(
        symbol="greet",
        root="/tmp/does_not_exist_xyz_999",
    )

    assert result.success is False
    assert result.error is not None
    assert "Failed to find symbol" in result.error

@pytest.mark.asyncio
async def test_run_no_match_returns_success_with_empty_list(tmp_path: Path):
    (tmp_path / "test.py").write_text(
        "def other():\n    pass\n",
        encoding="utf-8",
    )

    tool = FindSymbolTool()
    result = await tool.run(symbol="not_there", root=str(tmp_path))

    assert result.success is True
    assert result.output == []
    assert result.metadata["matches"] == 0


# ---------------------------------------------------------------------------
# _find() — compat directe
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_find_direct_call(tmp_path: Path):
    """La méthode _find() doit rester accessible pour compatibilité."""
    (tmp_path / "test.py").write_text(
        "def greet():\n    pass\n",
        encoding="utf-8",
    )

    tool = FindSymbolTool()
    results = await tool._find(
        symbol_name="greet",
        root=str(tmp_path),
        symbol_type="all",
        language="python",
    )

    assert isinstance(results, list)
    assert len(results) == 1
    assert results[0]["name"] == "greet"
