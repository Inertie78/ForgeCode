# tests/ast/test_ast_insert.py

import pytest

@pytest.mark.asyncio
async def test_ast_insert_code_e2e(tmp_path, tool_registry):
    file_path = tmp_path / "sample.py"
    file_path.write_text("def test():\n    x = 1\n    return x\n")

    result = await tool_registry["ast_edit"].run(
        path=str(file_path),
        language="python",
        operation="insert_after",
        target={"symbol": "x"},
        code="y = x + 1",
    )

    content = file_path.read_text()

    assert "y = x + 1" in content
    assert result["summary"] != ""

