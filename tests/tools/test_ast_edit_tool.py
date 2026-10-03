# tests/tools/test_ast_edit_tool.py

import pytest
from forgecode.tools.ast.tool import ASTEditTool


class DummyOps:
    def __init__(self):
        self.called = None

    def rename_symbol(self, code, target):
        self.called = "rename_symbol"
        return code.replace(target["symbol"], target["new_name"]), "Renamed symbol"

    def rename_function(self, code, target):
        self.called = "rename_function"
        return code, "Renamed function"

    def delete_function(self, code, target):
        self.called = "delete_function"
        return code, "Deleted function"

    def insert_code(self, code, target, new):
        self.called = "insert_code"
        return code + new, "Inserted code"

    def replace_function_body(self, code, target, new):
        self.called = "replace_function_body"
        return new, "Replaced body"


# --- CORRECTION : Fake read async ---
async def fake_read(self, path):
    """Lecture asynchrone pour les tests."""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@pytest.mark.asyncio
async def test_ast_edit_rename_symbol(monkeypatch, tmp_path):
    """Test du renommage de symbole via AST."""

    p = tmp_path / "x.py"
    p.write_text("x = 1")

    monkeypatch.setattr(
        "forgecode.tools.ast.tool._core.ASTOperations",
        lambda lang: DummyOps()
    )

    monkeypatch.setattr(
        "forgecode.tools.ast.reader.AstFileReader.read",
        fake_read  # ← Maintenant async
    )

    tool = ASTEditTool()
    result = await tool.run(str(p), "python", "rename_symbol", {"symbol": "x", "new_name": "y"})

    assert result is not None
    assert isinstance(result, dict)
    assert "patch" in result
    assert "preview" in result
    assert "summary" in result
    assert "y = 1" in result["preview"]
    assert "Renamed symbol" in result["summary"]


@pytest.mark.asyncio
async def test_ast_edit_rename_function(monkeypatch, tmp_path):
    """Test du renommage de fonction via AST."""

    p = tmp_path / "x.py"
    p.write_text("def hello(): pass")

    monkeypatch.setattr(
        "forgecode.tools.ast.tool._core.ASTOperations",
        lambda lang: DummyOps()
    )

    monkeypatch.setattr(
        "forgecode.tools.ast.reader.AstFileReader.read",
        fake_read
    )

    tool = ASTEditTool()
    result = await tool.run(str(p), "python", "rename_function", {"function": "hello", "new_name": "hi"})

    assert result is not None
    assert isinstance(result, dict)
    assert "patch" in result
    assert "summary" in result
    assert "Renamed function" in result["summary"]


@pytest.mark.asyncio
async def test_ast_edit_delete_function(monkeypatch, tmp_path):
    """Test de suppression de fonction via AST."""

    p = tmp_path / "x.py"
    p.write_text("def hello(): pass")

    monkeypatch.setattr(
        "forgecode.tools.ast.tool._core.ASTOperations",
        lambda lang: DummyOps()
    )

    monkeypatch.setattr(
        "forgecode.tools.ast.reader.AstFileReader.read",
        fake_read
    )

    tool = ASTEditTool()
    result = await tool.run(str(p), "python", "delete_function", {"function": "hello"})

    assert result is not None
    assert isinstance(result, dict)
    assert "patch" in result
    assert "Deleted function" in result["summary"]


@pytest.mark.asyncio
async def test_ast_edit_replace_body(monkeypatch, tmp_path):
    """Test de remplacement de corps de fonction via AST."""

    p = tmp_path / "x.py"
    p.write_text("def greet(name): return 'Hello, ' + name")

    monkeypatch.setattr(
        "forgecode.tools.ast.tool._core.ASTOperations",
        lambda lang: DummyOps()
    )

    monkeypatch.setattr(
        "forgecode.tools.ast.reader.AstFileReader.read",
        fake_read
    )

    tool = ASTEditTool()
    result = await tool.run(
        str(p),
        "python",
        "replace_body",
        {"function": "greet", "new_body": "return f'Hello, {name}!'"}
    )

    assert result is not None
    assert isinstance(result, dict)
    assert "patch" in result
    assert "Replaced body" in result["summary"]


@pytest.mark.asyncio
async def test_ast_edit_insert_code(monkeypatch, tmp_path):
    """Test d'insertion de code via AST."""

    p = tmp_path / "x.py"
    p.write_text("print('Hello')")

    monkeypatch.setattr(
        "forgecode.tools.ast.tool._core.ASTOperations",
        lambda lang: DummyOps()
    )

    monkeypatch.setattr(
        "forgecode.tools.ast.reader.AstFileReader.read",
        fake_read
    )

    tool = ASTEditTool()
    result = await tool.run(
        str(p),
        "python",
        "insert_code",
        {"position": "end"},
        code="\nprint('World')"
    )

    assert result is not None
    assert isinstance(result, dict)
    assert "patch" in result
    assert "Inserted code" in result["summary"]


@pytest.mark.asyncio
async def test_ast_edit_unknown_operation(monkeypatch, tmp_path):
    """Test d'une opération inconnue."""

    p = tmp_path / "x.py"
    p.write_text("x = 1")

    monkeypatch.setattr(
        "forgecode.tools.ast.tool._core.ASTOperations",
        lambda lang: DummyOps()
    )

    monkeypatch.setattr(
        "forgecode.tools.ast.reader.AstFileReader.read",
        fake_read
    )

    tool = ASTEditTool()
    result = await tool.run(str(p), "python", "unknown_operation", {})

    assert result is not None
    assert isinstance(result, dict)
    assert "error" in result
    assert "Unknown operation" in result["error"]
