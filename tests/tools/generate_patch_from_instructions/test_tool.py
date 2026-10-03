# tests/tools/generate_patch_from_instructions/test_tool.py

import pytest

from forgecode.tools.patch.generate_patch_from_instructions.tool import (
    GeneratePatchFromInstructionsTool,
)

from .conftest import FakeContext, FakeLLM, FakeSandbox


def _make_tool(
    llm=None,
    sandbox=None,
):
    """
    Helper qui construit un tool avec sandbox patchée.

    Le sandbox est injecté en patchant get_sandbox() sur l'instance,
    ce qui évite de dépendre de l'implémentation interne de Tool.
    """
    ctx = FakeContext(sandbox=sandbox) if sandbox is not None else None

    tool = GeneratePatchFromInstructionsTool(
        llm=llm,       # type: ignore[arg-type]
        context=ctx,
    )

    if sandbox is not None:
        tool.get_sandbox = lambda: sandbox  # type: ignore[method-assign]

    return tool


class TestToolInit:
    def test_with_llm(self):
        llm = FakeLLM()
        tool = _make_tool(llm=llm)
        assert tool.llm is llm

    def test_without_llm_no_context(self):
        tool = _make_tool()
        assert tool.llm is None


@pytest.mark.asyncio
class TestRunErrors:
    async def test_no_llm(self):
        tool = _make_tool()
        r = await tool.run(path="f.py", instructions="add docstring")
        assert r.success is False
        assert r.error is not None
        assert "LLM" in r.error

    async def test_empty_path(self, sandbox):
        tool = _make_tool(llm=FakeLLM(), sandbox=sandbox)
        r = await tool.run(path="", instructions="add docstring")
        assert r.success is False

    async def test_empty_instructions(self, sandbox):
        tool = _make_tool(llm=FakeLLM(), sandbox=sandbox)
        r = await tool.run(path="f.py", instructions="")
        assert r.success is False


@pytest.mark.asyncio
class TestRunAlreadyCorrect:
    async def test_skips_llm_if_already_correct(self, workspace, sandbox):
        target = workspace / "f.py"
        target.write_text('def f():\n    """docstring"""\n    pass\n')

        llm = FakeLLM()
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="add a docstring")

        assert r.success is True
        assert r.metadata.get("skipped") is True
        assert len(llm.calls) == 0  # LLM pas appelé


@pytest.mark.asyncio
class TestRunGeneratesPatch:
    async def test_full_flow_with_patch(self, workspace, sandbox):
        target = workspace / "f.py"
        target.write_text("def f():\n    return 1\n")

        new_code = "def f():\n    return 2\n"
        llm = FakeLLM(response_text=new_code)
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="change return value")

        assert r.success is True
        assert r.metadata.get("changed") is True
        assert r.output is not None
        assert "return 2" in r.output
        assert len(llm.calls) == 1  # LLM appelé

    async def test_invalid_token_in_response(self, workspace, sandbox):
        """
        Les tokens de transport sont silencieusement retirés par
        clean_llm_output. Le patch reste valide si le code résultant
        est cohérent.
        """
        target = workspace / "f.py"
        target.write_text("def f():\n    return 1\n")

        llm = FakeLLM(response_text="def f():\n    return 2<|im_end|>\n")
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="change")

        # Le token est retiré, mais un patch est généré
        assert r.success is True
        assert r.output is not None
        assert "<|im_end|>" not in r.output
        assert "return 2" in r.output

    async def test_empty_response(self, workspace, sandbox):
        target = workspace / "f.py"
        target.write_text("def f():\n    return 1\n")

        llm = FakeLLM(response_text="")
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="change")

        assert r.success is False

    async def test_no_def_in_response(self, workspace, sandbox):
        """Une réponse LLM vide/invalide est rejetée."""
        target = workspace / "f.py"
        target.write_text("def f():\n    return 1\n")

        llm = FakeLLM(response_text="just some text without def")
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="change")

        assert r.success is False
        assert r.error is not None
        # Accepte les deux messages possibles selon l'ordre des vérifications
        assert (
            "empty" in r.error.lower()
            or "def" in r.error.lower()
        )

    async def test_no_change_response(self, workspace, sandbox):
        """
        Si le LLM renvoie le même code avec un newline final
        supplémentaire, clean_llm_output préserve le newline
        et le patch est vide.
        """
        target = workspace / "f.py"
        target.write_text("def f():\n    return 1\n")

        # Deux \n à la fin pour que clean_llm_output préserve le newline final
        llm = FakeLLM(response_text="def f():\n    return 1\n\n")
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="do nothing")

        assert r.success is True
        assert r.metadata.get("changed") is False


@pytest.mark.asyncio
class TestRunFileErrors:
    async def test_file_not_found(self, workspace, sandbox):
        llm = FakeLLM()
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="nonexistent.py", instructions="x")

        assert r.success is False
        assert r.error is not None
        assert "not found" in r.error.lower()

    async def test_path_escapes_sandbox(self, workspace, sandbox):
        llm = FakeLLM()
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="../../etc/passwd", instructions="x")

        assert r.success is False


@pytest.mark.asyncio
class TestRunLlmErrors:
    async def test_llm_raises(self, workspace, sandbox):
        target = workspace / "f.py"
        target.write_text("def f():\n    return 1\n")

        llm = FakeLLM(exception=RuntimeError("boom"))
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="change")

        assert r.success is False
        assert r.error is not None
        assert "LLM error" in r.error
