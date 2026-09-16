# tests/ast/test_ast_sandbox.py

import pytest

def test_ast_edit_sandbox_security(tmp_path, tool_registry):
    safe_file = tmp_path / "safe.py"
    safe_file.write_text("def foo():\n    return 1\n")

    ast_edit = tool_registry["ast_edit"]

    with pytest.raises(Exception):
        ast_edit.run(
            path="/etc/passwd",
            language="python",
            operation="rename_symbol",
            target={"symbol": "foo", "new_name": "bar"},
        )

    with pytest.raises(Exception):
        ast_edit.run(
            path=str(tmp_path / "../escape.py"),
            language="python",
            operation="rename_symbol",
            target={"symbol": "foo", "new_name": "bar"},
        )

    with pytest.raises(Exception):
        ast_edit.run(
            path=str(tmp_path / "subdir/../../../evil.py"),
            language="python",
            operation="delete_function",
            target={"name": "evil"},
        )

    result = ast_edit.run(
        path=str(safe_file),
        language="python",
        operation="rename_symbol",
        target={"symbol": "foo", "new_name": "bar"},
    )

    assert "patch" in result
    assert "bar" in safe_file.read_text()
