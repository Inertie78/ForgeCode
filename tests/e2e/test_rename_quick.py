# tests/e2e/test_rename_quick.py
import asyncio
from pathlib import Path
import tempfile
import pytest


@pytest.mark.asyncio
async def test_rename_quick():
    """Test corrigé du renommage."""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write("def foo():\n    return 1\n")
        file_path = f.name
    
    try:
        from tools.ast.tool import ASTEditTool
        
        # Contexte avec workspace_root mais sans sandbox
        class TestContext:
            def __init__(self, workspace_root):
                self.workspace_root = workspace_root
                self.registry = {}
                self.sandbox = None
        
        ctx = TestContext(str(Path(file_path).parent))
        
        tool = ASTEditTool()
        tool.context = ctx
        
        # Utiliser le nom du fichier relatif
        result = await tool.run(
            path=Path(file_path).name,
            language="python",
            operation="rename_symbol",
            target={"symbol": "foo", "new_name": "bar"}
        )
        
        content = Path(file_path).read_text()
        print(f"Contenu: {content}")
        print(f"Résultat: {result}")
        
        assert "def bar" in content, "bar devrait être présent"
        assert "def foo" not in content, "foo ne devrait pas être présent"
        
        print("✅ Test réussi !")
        
    finally:
        if Path(file_path).exists():
            Path(file_path).unlink()