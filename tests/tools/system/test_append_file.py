# tests/tools/system/test_append_file.py

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.tools.system.append_file import (
    AppendFileArgs,
    AppendFileTool,
)


# ---------------------------------------------------------------------------
# FAKE CONTEXT / SANDBOX
# ---------------------------------------------------------------------------


class FakeSandbox:
    """Sandbox minimale pour tests."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def resolve(self, path: str) -> Path:
        candidate = Path(path)
        if candidate.is_absolute():
            return candidate.resolve()
        return (self.root / candidate).resolve()


class FakeContext:
    """Contexte minimal compatible ToolContextProtocol."""

    def __init__(self, sandbox: FakeSandbox | None) -> None:
        self.sandbox = sandbox
        self.registry = None
        self.workspace_root = sandbox.root if sandbox else None


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------


@pytest.fixture
def sandbox(tmp_path: Path) -> FakeSandbox:
    return FakeSandbox(tmp_path)


@pytest.fixture
def tool(sandbox: FakeSandbox) -> AppendFileTool:
    return AppendFileTool(context=FakeContext(sandbox))


@pytest.fixture
def tool_no_context() -> AppendFileTool:
    return AppendFileTool()


@pytest.fixture
def tool_no_sandbox() -> AppendFileTool:
    return AppendFileTool(context=FakeContext(None))


# ===========================================================================
# API PUBLIQUE
# ===========================================================================


def test_tool_name():
    assert AppendFileTool.name == "append_file"


def test_tool_description():
    assert AppendFileTool.description
    assert "sandbox" in AppendFileTool.description.lower()


# ===========================================================================
# ARGS
# ===========================================================================


def test_args_validation():
    args = AppendFileArgs(path="x.py", content="hello")
    assert args.path == "x.py"
    assert args.content == "hello"


def test_args_requires_path():
    with pytest.raises(Exception):
        AppendFileArgs(content="hello")  # type: ignore[call-arg]


def test_args_requires_content():
    with pytest.raises(Exception):
        AppendFileArgs(path="x.py")  # type: ignore[call-arg]


# ===========================================================================
# ERREURS DE CONTEXTE
# ===========================================================================


@pytest.mark.asyncio
async def test_no_context_returns_error(tool_no_context: AppendFileTool):
    result = await tool_no_context.run(path="x.py", content="hello")

    assert result.success is False
    assert result.error is not None
    assert "context" in result.error.lower()


@pytest.mark.asyncio
async def test_no_sandbox_returns_error(tool_no_sandbox: AppendFileTool):
    result = await tool_no_sandbox.run(path="x.py", content="hello")

    assert result.success is False
    assert result.error is not None
    assert "sandbox" in result.error.lower()


# ===========================================================================
# CRÉATION DE FICHIER
# ===========================================================================


@pytest.mark.asyncio
async def test_creates_file_if_missing(
    tool: AppendFileTool,
    tmp_path: Path,
):
    result = await tool.run(path="new.py", content="print('hi')\n")

    assert result.success is True
    assert result.error is None
    assert result.metadata["action"] == "created"
    assert (tmp_path / "new.py").read_text(encoding="utf-8") == "print('hi')\n"


@pytest.mark.asyncio
async def test_creates_parent_dirs(
    tool: AppendFileTool,
    tmp_path: Path,
):
    result = await tool.run(
        path="deep/nested/file.py",
        content="x = 1\n",
    )

    assert result.success is True
    target = tmp_path / "deep" / "nested" / "file.py"
    assert target.exists()
    assert target.read_text(encoding="utf-8") == "x = 1\n"


@pytest.mark.asyncio
async def test_create_empty_content(
    tool: AppendFileTool,
    tmp_path: Path,
):
    result = await tool.run(path="empty.py", content="")

    assert result.success is True
    assert (tmp_path / "empty.py").exists()
    assert (tmp_path / "empty.py").read_text(encoding="utf-8") == ""


@pytest.mark.asyncio
async def test_create_returns_bytes_written(
    tool: AppendFileTool,
):
    result = await tool.run(path="new.py", content="hello")

    assert result.success is True
    assert result.metadata["bytes_written"] == 5


@pytest.mark.asyncio
async def test_create_output_message(
    tool: AppendFileTool,
):
    result = await tool.run(path="new.py", content="x")

    assert result.success is True
    assert "File created" in result.output
    assert "new.py" in result.output


@pytest.mark.asyncio
async def test_create_unicode_content(
    tool: AppendFileTool,
    tmp_path: Path,
):
    result = await tool.run(
        path="unicode.py",
        content="é = 'héllo'\n",
    )

    assert result.success is True
    content = (tmp_path / "unicode.py").read_text(encoding="utf-8")
    assert "héllo" in content


# ===========================================================================
# APPEND
# ===========================================================================


@pytest.mark.asyncio
async def test_append_adds_newline_if_missing(
    tool: AppendFileTool,
    tmp_path: Path,
):
    """Fichier sans newline final → newline ajouté avant le contenu."""
    (tmp_path / "file.py").write_text("line1", encoding="utf-8")

    result = await tool.run(path="file.py", content="line2")

    assert result.success is True
    assert result.metadata["action"] == "appended"
    assert (tmp_path / "file.py").read_text(encoding="utf-8") == "line1\nline2"


@pytest.mark.asyncio
async def test_append_no_extra_newline_if_present(
    tool: AppendFileTool,
    tmp_path: Path,
):
    """Fichier avec newline final → pas de newline ajouté."""
    (tmp_path / "file.py").write_text("line1\n", encoding="utf-8")

    result = await tool.run(path="file.py", content="line2")

    assert result.success is True
    assert (tmp_path / "file.py").read_text(encoding="utf-8") == "line1\nline2"


@pytest.mark.asyncio
async def test_append_to_empty_file(
    tool: AppendFileTool,
    tmp_path: Path,
):
    """Fichier vide → pas de newline ajouté avant."""
    (tmp_path / "file.py").write_text("", encoding="utf-8")

    result = await tool.run(path="file.py", content="content")

    assert result.success is True
    assert (tmp_path / "file.py").read_text(encoding="utf-8") == "content"


@pytest.mark.asyncio
async def test_append_multiple_times(
    tool: AppendFileTool,
    tmp_path: Path,
):
    await tool.run(path="file.py", content="line1\n")
    await tool.run(path="file.py", content="line2\n")
    await tool.run(path="file.py", content="line3\n")

    assert (
        tmp_path / "file.py"
    ).read_text(encoding="utf-8") == "line1\nline2\nline3\n"


@pytest.mark.asyncio
async def test_append_returns_bytes_appended(
    tool: AppendFileTool,
    tmp_path: Path,
):
    (tmp_path / "file.py").write_text("a\n", encoding="utf-8")

    result = await tool.run(path="file.py", content="hello")

    assert result.success is True
    assert result.metadata["bytes_appended"] == 5


@pytest.mark.asyncio
async def test_append_output_message(
    tool: AppendFileTool,
    tmp_path: Path,
):
    (tmp_path / "file.py").write_text("x\n", encoding="utf-8")

    result = await tool.run(path="file.py", content="y")

    assert result.success is True
    assert "appended" in result.output.lower()
    assert "file.py" in result.output


@pytest.mark.asyncio
async def test_append_multiline_content(
    tool: AppendFileTool,
    tmp_path: Path,
):
    (tmp_path / "file.py").write_text("existing\n", encoding="utf-8")

    result = await tool.run(
        path="file.py",
        content="line1\nline2\nline3\n",
    )

    assert result.success is True
    content = (tmp_path / "file.py").read_text(encoding="utf-8")
    assert content == "existing\nline1\nline2\nline3\n"


# ===========================================================================
# ERREURS MÉTIER
# ===========================================================================


@pytest.mark.asyncio
async def test_error_on_directory(
    tool: AppendFileTool,
    tmp_path: Path,
):
    (tmp_path / "adir").mkdir()

    result = await tool.run(path="adir", content="x")

    assert result.success is False
    assert result.error is not None
    assert "not a file" in result.error.lower()


@pytest.mark.asyncio
async def test_error_metadata_has_path(
    tool: AppendFileTool,
    tmp_path: Path,
):
    (tmp_path / "adir").mkdir()

    result = await tool.run(path="adir", content="x")

    assert result.success is False
    assert result.metadata.get("path") == "adir"


# ===========================================================================
# CAS LIMITES
# ===========================================================================


@pytest.mark.asyncio
async def test_append_content_with_special_chars(
    tool: AppendFileTool,
    tmp_path: Path,
):
    (tmp_path / "file.py").write_text("a\n", encoding="utf-8")

    result = await tool.run(
        path="file.py",
        content="# line with 'quotes' and \"double\"\n",
    )

    assert result.success is True
    content = (tmp_path / "file.py").read_text(encoding="utf-8")
    assert "quotes" in content


@pytest.mark.asyncio
async def test_create_then_append(
    tool: AppendFileTool,
    tmp_path: Path,
):
    """Créer un fichier puis append dans la foulée."""
    r1 = await tool.run(path="new.py", content="line1\n")
    assert r1.success is True
    assert r1.metadata["action"] == "created"

    r2 = await tool.run(path="new.py", content="line2\n")
    assert r2.success is True
    assert r2.metadata["action"] == "appended"

    assert (
        tmp_path / "new.py"
    ).read_text(encoding="utf-8") == "line1\nline2\n"


@pytest.mark.asyncio
async def test_append_only_newline_content(
    tool: AppendFileTool,
    tmp_path: Path,
):
    """Append d'un simple \\n."""
    (tmp_path / "file.py").write_text("x\n", encoding="utf-8")

    result = await tool.run(path="file.py", content="\n")

    assert result.success is True
    assert (tmp_path / "file.py").read_text(encoding="utf-8") == "x\n\n"
