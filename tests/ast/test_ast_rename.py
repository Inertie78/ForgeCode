# tests/ast/test_ast_rename.py

import pytest

@pytest.mark.asyncio
async def test_ast_rename_symbol_e2e(tmp_path, tool_registry):
    file_path = tmp_path / "sample.py"
    file_path.write_text("def foo():\n    return foo_value\n")

    result = await tool_registry["ast_edit"].run(
        path=str(file_path),
        language="python",
        operation="rename_symbol",
        target={"symbol": "foo", "new_name": "bar"},
    )

    assert "patch" in result
    assert "bar" in file_path.read_text()
    assert result["summary"] != ""
