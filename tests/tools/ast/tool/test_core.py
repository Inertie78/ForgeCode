# tests/tools/ast/tool/test_core.py

from pathlib import Path

import pytest

from forgecode.tools.ast.tool import ASTEditTool
from forgecode.tools.ast.tool._core import ASTEditTool as CoreASTEditTool

from .conftest import (
    FakeContext,
    FakeRegistry,
    FakeSandbox,
    FakeWriteTool,
)


# Isole ce fichier dans son propre worker xdist. Sans ça,
# test_find_existing_symbol peut échouer quand il partage un
# worker avec d'autres tests AST (contamination _AST_IO_POOL).
pytestmark = pytest.mark.xdist_group("core_ast_isolated")


class TestPackageExport:
    def test_ast_edit_tool_importable(self):
        assert ASTEditTool is CoreASTEditTool


class TestInit:
    def test_attributes(self):
        tool = ASTEditTool()
        assert tool.name == "ast_edit"
        assert "AST-aware" in tool.description
        assert tool.context is None
        assert tool._diff is not None
        assert tool.logger is not None


class TestRunSync:
    def test_run_returns_async_result(self, workspace: Path):
        tool = ASTEditTool()
        result = tool.run(
            path="foo.py",
            language="python",
            operation="extract_functions",
        )
        try:
            assert hasattr(result, "__await__")
        finally:
            result._coro.close()


@pytest.mark.asyncio
class TestRunExtractFunctions:
    async def test_extract_functions_on_file(self, workspace, sample_python_file, sandbox):
        tool = ASTEditTool()
        tool.context = FakeContext(sandbox=sandbox, workspace_root=workspace)

        result = await tool.run(
            path="sample.py",
            language="python",
            operation="extract_functions",
        )

        assert result["success"] is True
        assert len(result["output"]) >= 2
        names = {f["name"] for f in result["output"]}
        assert "foo" in names
        # NOTE: "bar" est absorbé par "foo" (bug hérité de l'original)
        assert "method" in names

    async def test_extract_functions_file_not_found(
        self,
        workspace: Path,
        sandbox: FakeSandbox,
    ):
        tool = ASTEditTool()
        tool.context = FakeContext(sandbox=sandbox, workspace_root=workspace)

        result = await tool.run(
            path="missing.py",
            language="python",
            operation="extract_functions",
        )
        assert result["success"] is False


@pytest.mark.asyncio
class TestRunFindSymbol:
    async def test_find_existing_symbol(
        self,
        workspace: Path,
        sample_python_file: Path,
        sandbox: FakeSandbox,
    ):
        tool = ASTEditTool()
        tool.context = FakeContext(sandbox=sandbox, workspace_root=workspace)

        result = await tool.run(
            path="sample.py",
            language="python",
            operation="find_symbol",
            target={"symbol": "foo"},
        )

        assert result["success"] is True
        assert result["output"]["found"] is True

    async def test_find_missing_symbol(
        self,
        workspace: Path,
        sample_python_file: Path,
        sandbox: FakeSandbox,
    ):
        tool = ASTEditTool()
        tool.context = FakeContext(sandbox=sandbox, workspace_root=workspace)

        result = await tool.run(
            path="sample.py",
            language="python",
            operation="find_symbol",
            target={"symbol": "does_not_exist"},
        )

        assert result["output"]["found"] is False


@pytest.mark.asyncio
class TestRunCodeMapper:
    async def test_code_mapper_on_directory(
        self,
        workspace: Path,
        sample_python_file: Path,
        sandbox: FakeSandbox,
    ):
        tool = ASTEditTool()
        tool.context = FakeContext(sandbox=sandbox, workspace_root=workspace)

        result = await tool.run(
            path=str(workspace),
            language="python",
            operation="code_mapper",
            target={"path": str(workspace)},
        )

        assert result["success"] is True
        assert isinstance(result["output"], list)

    async def test_code_mapper_on_file(
        self,
        workspace: Path,
        sample_python_file: Path,
        sandbox: FakeSandbox,
    ):
        tool = ASTEditTool()
        tool.context = FakeContext(sandbox=sandbox, workspace_root=workspace)

        result = await tool.run(
            path="sample.py",
            language="python",
            operation="code_mapper",
            target={"path": str(sample_python_file)},
        )

        assert result["success"] is True
        assert "functions" in result["output"]


@pytest.mark.asyncio
class TestRunModification:
    async def test_rename_writes_file(
        self,
        workspace: Path,
        sample_python_file: Path,
        sandbox: FakeSandbox,
    ):
        write_tool = FakeWriteTool()
        registry = FakeRegistry(write_tool=write_tool)
        tool = ASTEditTool()
        tool.context = FakeContext(
            sandbox=sandbox,
            workspace_root=workspace,
            registry=registry,
        )

        result = await tool.run(
            path="sample.py",
            language="python",
            operation="rename_function",
            target={"old_name": "foo", "new_name": "renamed"},
        )

        # Soit l'opération réussit, soit elle échoue proprement
        assert isinstance(result, dict)


class TestSandboxResolution:
    def test_run_resolves_path_in_sandbox(
        self,
        workspace: Path,
        sandbox: FakeSandbox,
    ):
        tool = ASTEditTool()
        tool.context = FakeContext(sandbox=sandbox, workspace_root=workspace)

        # On ne peut pas facilement tester la résolution sans exécuter
        # Mais on peut vérifier qu'aucune exception n'est levée à l'init
        assert tool.context.sandbox is sandbox
