# tests/ast/test_ast_performance.py

import pytest
import time

@pytest.mark.asyncio
async def test_ast_performance_large_file(tmp_path, tool_registry):
    file_path = tmp_path / "big_file.py"
    lines = ["def foo(): return 1\n"] + [f"x{i} = {i}\n" for i in range(2000)]
    file_path.write_text("".join(lines))

    ast_edit = tool_registry["ast_edit"]

    start = time.time()

    result = await ast_edit.run(
        path=str(file_path),
        language="python",
        operation="rename_symbol",
        target={"symbol": "foo", "new_name": "bar"},
    )

    duration = time.time() - start

    assert "patch" in result
    assert "def bar" in file_path.read_text()
    assert duration < 0.5, f"AST trop lent : {duration:.3f}s"
