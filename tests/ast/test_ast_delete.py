# tests/ast/test_ast_delete.py

import pytest

@pytest.mark.asyncio
async def test_ast_delete_function_e2e(tmp_path, tool_registry):
    file_path = tmp_path / "sample.py"
    file_path.write_text("def remove_me():\n    pass\n\ndef keep():\n    return 1\n")

    result = await tool_registry["ast_edit"].run(
        path=str(file_path),
        language="python",
        operation="delete_function",
        target={"name": "remove_me"},
    )

    content = file_path.read_text()

    assert "remove_me" not in content
    assert "keep" in content
    assert result["summary"] != ""
