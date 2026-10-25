# tests/tools/patch/generate_patch_from_instructions/test_tool.py

import pytest

from forgecode.tools.patch.generate_patch_from_instructions.tool import (
    GeneratePatchFromInstructionsTool,
)

from .conftest import FakeContext, FakeLLM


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
        llm=llm,
        context=ctx,
    )

    if sandbox is not None:
        tool.get_sandbox = lambda: sandbox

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
        """Une réponse non-Python est rejetée.

        Note : le message d'erreur peut être :
            - "is not valid Python" (si le LLM retourne du texte non-Python
            mais assez long pour passer le size check)
            - "empty" (si le LLM retourne une chaîne vide)
            - "fragment" (si le LLM retourne du texte trop court,
            détecté par le fallback full-file)
        """
        target = workspace / "f.py"
        target.write_text("def f():\n    return 1\n")

        llm = FakeLLM(response_text="just some text without def")
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(path="f.py", instructions="change")

        assert r.success is False
        assert r.error is not None
        # Accepter les 3 messages possibles
        error_lower = r.error.lower()
        assert (
            "valid python" in error_lower
            or "empty" in error_lower
            or "fragment" in error_lower
        ), f"Unexpected error message: {r.error}"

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

@pytest.mark.asyncio
class TestAcceptsPythonWithoutDef:
    """
    Un fichier Python valide n'a PAS besoin de contenir 'def'.
    Scripts, modules d'imports et fichiers de constantes sont valides.
    """

    async def test_accepts_script_without_def(self, workspace, sandbox):
        """
        Un script Python (imports + instructions) sans 'def' doit
        être accepté. Avant le fix, il était rejeté par 'no def'.
        """
        target = workspace / "main.py"
        target.write_text(
            "from solution import parse_int\n"
            "print(parse_int('42'))\n",
            encoding="utf-8",
        )

        new_code = (
            "from solution import Parser\n"
            "\n"
            "if __name__ == '__main__':\n"
            "    print(Parser().parse_int('42'))\n"
        )

        llm = FakeLLM(response_text=new_code)
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(
            path="main.py",
            instructions="Use Parser instead of parse_int",
        )

        assert r.success is True, (
            f"Expected success, got: {r.error}"
        )
        assert r.output is not None
        assert "Parser" in r.output

    async def test_accepts_module_with_only_imports(
        self, workspace, sandbox,
    ):
        """Un module avec uniquement des imports est valide."""
        target = workspace / "init.py"
        target.write_text("# old\n", encoding="utf-8")

        new_code = (
            "from .parser import Parser\n"
            "from .utils import clean\n"
        )

        llm = FakeLLM(response_text=new_code)
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(
            path="init.py",
            instructions="Add imports",
        )

        assert r.success is True, (
            f"Expected success, got: {r.error}"
        )

    async def test_rejects_syntactically_invalid_python(
        self, workspace, sandbox,
    ):
        """Un code Python syntaxiquement invalide doit rester rejeté."""
        target = workspace / "broken.py"
        target.write_text("x = 1\n", encoding="utf-8")

        # SyntaxError : parenthèse ouvrante sans fermeture
        llm = FakeLLM(response_text="def foo(\n")
        tool = _make_tool(llm=llm, sandbox=sandbox)

        r = await tool.run(
            path="broken.py",
            instructions="Refactor",
        )

        assert r.success is False
        assert r.error is not None
        assert "valid Python" in r.error
