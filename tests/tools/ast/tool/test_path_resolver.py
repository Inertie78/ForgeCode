# tests/tools/ast/tool/test_path_resolver.py

from pathlib import Path

import pytest

from forgecode.tools.ast.tool.path_resolver import (
    _resolve_via_workspace,
    resolve_path_in_sandbox,
)

from .conftest import FakeContext, FakeSandbox


class TestNoContext:
    def test_none_context_returns_path(self):
        assert resolve_path_in_sandbox(None, "foo.py") == "foo.py"


class TestSandboxResolve:
    def test_uses_sandbox_resolve(self, workspace: Path):
        sandbox = FakeSandbox(str(workspace))
        ctx = FakeContext(sandbox=sandbox)

        result = resolve_path_in_sandbox(ctx, "foo.py")
        assert result == str((workspace / "foo.py").resolve())

    def test_sandbox_resolve_raises_permission_error(self):
        class BrokenSandbox:
            def resolve(self, path):
                raise ValueError("bad path")

        ctx = FakeContext(sandbox=BrokenSandbox())

        with pytest.raises(PermissionError, match="Path escapes sandbox"):
            resolve_path_in_sandbox(ctx, "foo.py")


class TestFallbackWorkspace:
    def test_relative_path(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)

        result = resolve_path_in_sandbox(ctx, "foo.py")
        assert result == str((workspace / "foo.py").resolve())

    def test_absolute_path_inside_workspace(self, workspace: Path):
        target = workspace / "foo.py"
        ctx = FakeContext(workspace_root=workspace)

        result = resolve_path_in_sandbox(ctx, str(target))
        assert result == str(target.resolve())

    def test_path_outside_workspace_raises(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)

        with pytest.raises(PermissionError, match="escapes sandbox"):
            resolve_path_in_sandbox(ctx, "/etc/passwd")

    def test_relative_path_escape_raises(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)

        with pytest.raises(PermissionError, match="escapes sandbox"):
            resolve_path_in_sandbox(ctx, "../../../etc/passwd")


class TestNoSandboxNoWorkspace:
    def test_returns_path_unchanged(self):
        ctx = FakeContext(sandbox=None, workspace_root=None)
        assert resolve_path_in_sandbox(ctx, "foo.py") == "foo.py"


class TestResolveViaWorkspace:
    def test_relative(self, tmp_path: Path):
        root = str(tmp_path)
        result = _resolve_via_workspace(root, "foo.py")
        assert result == str((tmp_path / "foo.py").resolve())

    def test_absolute_inside(self, tmp_path: Path):
        root = str(tmp_path)
        target = tmp_path / "sub" / "foo.py"
        result = _resolve_via_workspace(root, str(target))
        assert result == str(target.resolve())

    def test_escape(self, tmp_path: Path):
        root = str(tmp_path)
        with pytest.raises(PermissionError):
            _resolve_via_workspace(root, "/etc/passwd")
