# tests/e2e/test_pipeline_ast.py

import pytest

@pytest.mark.asyncio
async def test_ast_full_pipeline(orch, ctx, tmp_path, monkeypatch):
    file_path = tmp_path / "sample.py"
    file_path.write_text("def foo():\n    return 1\n")

    # CORRECTION : build_context est une méthode → self + query
    async def fake_context(self, query):
        return [{"path": str(file_path), "score": 1.0}]

    monkeypatch.setattr(
        "forgecode.core.context.context_manager.ContextManager.build_context",
        fake_context
    )

    ctx.user_input = "Rename foo to bar"
    ctx.workspace_root = str(tmp_path)

    result, meta = await orch.handle(ctx)

    content = file_path.read_text()
    assert "def bar" in content
    assert "def foo" not in content
    assert meta["timeline"]


@pytest.mark.asyncio
async def test_full_pipeline_ast_rename(orch, ctx, tmp_path, monkeypatch):
    file_path = tmp_path / "sample.py"
    file_path.write_text("def foo():\n    return 1\n")

    # ❗❗ CORRECTION : même erreur ici → il faut self + query
    async def fake_context(self, query):
        return [{"path": str(file_path), "score": 1.0}]

    monkeypatch.setattr(
        "forgecode.core.context.context_manager.ContextManager.build_context",
        fake_context
    )

    ctx.user_input = "In the file, rename the function definition from 'foo' to 'bar'."
    ctx.workspace_root = str(tmp_path)

    result, meta = await orch.handle(ctx)

    assert isinstance(meta, dict)
    assert "timeline" in meta
    assert len(meta["timeline"]) > 0

    content = file_path.read_text()
    assert "def bar" in content
    assert "def foo" not in content

    assert result is not None
