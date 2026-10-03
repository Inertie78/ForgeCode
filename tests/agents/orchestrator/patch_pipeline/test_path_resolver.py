# tests/agents/orchestrator/patch_pipeline/test_path_resolver.py

from pathlib import Path

from forgecode.agents.orchestrator.patch_pipeline.path_resolver import (
    resolve_workspace_path,
)

from .conftest import FakeContext


class TestBasicResolution:
    def test_relative_path_inside_workspace(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        result = resolve_workspace_path(ctx, "target.py")
        assert result == (workspace / "target.py").resolve()

    def test_absolute_path(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        abs_path = str(workspace / "target.py")
        result = resolve_workspace_path(ctx, abs_path)
        assert result == (workspace / "target.py").resolve()


class TestWorkspacePrefixStripping:
    def test_strips_workspace_name_prefix(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        path = f"{workspace.name}/target.py"
        result = resolve_workspace_path(ctx, path)
        assert result == (workspace / "target.py").resolve()


class TestSecurity:
    def test_rejects_path_escaping_workspace(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        result = resolve_workspace_path(ctx, "../outside.py")
        assert result is None

    def test_rejects_deeply_nested_escape(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        result = resolve_workspace_path(ctx, "a/../../outside.py")
        assert result is None


class TestInvalidInput:
    def test_none(self):
        ctx = FakeContext(workspace_root=Path("/tmp"))
        assert resolve_workspace_path(ctx, None) is None  # type: ignore[arg-type]

    def test_empty_string(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        assert resolve_workspace_path(ctx, "") is None

    def test_whitespace(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        assert resolve_workspace_path(ctx, "   ") is None

    def test_non_string(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        assert resolve_workspace_path(ctx, 42) is None  # type: ignore[arg-type]


class TestNoWorkspace:
    def test_no_workspace_returns_resolved(self):
        ctx = FakeContext(workspace_root=None)
        result = resolve_workspace_path(ctx, "target.py")
        assert result is not None
        assert result.name == "target.py"
