# tests/test_ast_operations.py

from tools.ast.operations import ASTOperations


def test_rename_symbol(monkeypatch):
    class DummyEditor:
        def __init__(self, language):
            pass

        def replace_identifier(self, code, old, new):
            return code.replace(old, new)

    # Patch EXACTEMENT là où ASTOperations a importé ASTEditor
    monkeypatch.setattr(
        "tools.ast.operations.ASTEditor",
        DummyEditor
    )

    ops = ASTOperations("python")
    out, summary = ops.rename_symbol("x = 1", {"symbol": "x", "new_name": "y"})

    assert out == "y = 1"
    assert "Renamed" in summary
