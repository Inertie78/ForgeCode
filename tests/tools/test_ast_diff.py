# tests/tools/test_ast_diff.py

from forgecode.tools.ast.diff import DiffGenerator


def test_diff_generator():
    d = DiffGenerator()
    diff = d.generate("a", "b", "x.py")
    assert "---" in diff or "+++" in diff
