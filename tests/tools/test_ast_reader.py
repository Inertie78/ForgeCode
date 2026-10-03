# tests/tools/test_ast_reader.py

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from forgecode.core.exceptions import SandboxError
from forgecode.tools.ast.reader import AstFileReader


# ---------------------------------------------------------------------------
# FAKE CONTEXTS
# ---------------------------------------------------------------------------


class FakeSandbox:
    def __init__(self, root: Path) -> None:
        self.root = root

    def resolve(self, path: str) -> Path:
        candidate = Path(path)
        if candidate.is_absolute():
            return candidate.resolve()
        return (self.root / candidate).resolve()


class FakeContextWithSandbox:
    def __init__(self, sandbox: FakeSandbox) -> None:
        self.sandbox = sandbox
        self.workspace_root = sandbox.root


class FakeContextWithWorkspace:
    def __init__(self, workspace: Path) -> None:
        self.workspace_root = workspace
        # pas de sandbox


# ---------------------------------------------------------------------------
# MODE DIRECT (pas de contexte)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_read_direct_path(tmp_path: Path):
    p = tmp_path / "x.py"
    p.write_text("hello")

    reader = AstFileReader()
    assert await reader.read(str(p)) == "hello"


@pytest.mark.asyncio
async def test_read_direct_unicode(tmp_path: Path):
    p = tmp_path / "u.py"
    p.write_text("héllo wörld", encoding="utf-8")

    reader = AstFileReader()
    assert await reader.read(str(p)) == "héllo wörld"


@pytest.mark.asyncio
async def test_read_direct_empty_file(tmp_path: Path):
    p = tmp_path / "empty.py"
    p.write_text("")

    reader = AstFileReader()
    assert await reader.read(str(p)) == ""


@pytest.mark.asyncio
async def test_read_direct_missing_file(tmp_path: Path):
    reader = AstFileReader()
    with pytest.raises(FileNotFoundError):
        await reader.read(str(tmp_path / "missing.py"))


# ---------------------------------------------------------------------------
# MODE SANDBOX
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_read_via_sandbox(tmp_path: Path):
    (tmp_path / "x.py").write_text("via sandbox")
    sandbox = FakeSandbox(tmp_path)
    context = FakeContextWithSandbox(sandbox)

    reader = AstFileReader(context=context)
    assert await reader.read("x.py") == "via sandbox"


@pytest.mark.asyncio
async def test_read_via_sandbox_subdir(tmp_path: Path):
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "x.py").write_text("nested")

    sandbox = FakeSandbox(tmp_path)
    context = FakeContextWithSandbox(sandbox)

    reader = AstFileReader(context=context)
    assert await reader.read("sub/x.py") == "nested"


@pytest.mark.asyncio
async def test_read_via_sandbox_raises_runtime_error_on_invalid(tmp_path: Path):
    sandbox = MagicMock()
    sandbox.resolve.side_effect = SandboxError("outside")

    context = MagicMock()
    context.sandbox = sandbox
    context.workspace_root = None

    reader = AstFileReader(context=context)
    with pytest.raises(RuntimeError) as exc_info:
        await reader.read("../etc/passwd")

    assert "Invalid sandbox path" in str(exc_info.value)


# ---------------------------------------------------------------------------
# MODE WORKSPACE (pas de sandbox)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_read_via_workspace(tmp_path: Path):
    (tmp_path / "x.py").write_text("via workspace")
    context = FakeContextWithWorkspace(tmp_path)

    reader = AstFileReader(context=context)
    assert await reader.read("x.py") == "via workspace"


@pytest.mark.asyncio
async def test_read_via_workspace_absolute(tmp_path: Path):
    p = tmp_path / "x.py"
    p.write_text("absolute")
    context = FakeContextWithWorkspace(tmp_path)

    reader = AstFileReader(context=context)
    assert await reader.read(str(p)) == "absolute"


@pytest.mark.asyncio
async def test_read_via_workspace_escape_warning(
    tmp_path: Path,
    caplog,
):
    """Un chemin hors workspace déclenche un warning mais lit quand même."""
    other = tmp_path / "outside"
    other.mkdir()
    (other / "x.py").write_text("outside")

    workspace = tmp_path / "ws"
    workspace.mkdir()

    context = FakeContextWithWorkspace(workspace)
    reader = AstFileReader(context=context)

    # Chemin hors workspace
    result = await reader.read(str(other / "x.py"))
    assert result == "outside"


# ---------------------------------------------------------------------------
# FALLBACK
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_read_context_without_sandbox_or_workspace(tmp_path: Path):
    """Context sans sandbox ni workspace → fallback absolu."""
    p = tmp_path / "x.py"
    p.write_text("fallback")

    context = MagicMock()
    context.sandbox = None
    context.workspace_root = None

    reader = AstFileReader(context=context)
    assert await reader.read(str(p)) == "fallback"


# ---------------------------------------------------------------------------
# COMPATIBILITÉ API
# ---------------------------------------------------------------------------


def test_reader_instantiable_without_context():
    reader = AstFileReader()
    assert reader.context is None


def test_reader_instantiable_with_context():
    context = MagicMock()
    reader = AstFileReader(context=context)
    assert reader.context is context


@pytest.mark.asyncio
async def test_read_is_async():
    """read() doit être awaitable."""
    import inspect
    assert inspect.iscoroutinefunction(AstFileReader.read)
