# tests/tools/system/extract_to_file/test_tool.py

"""Tests du tool ExtractToFileTool."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.tools.system.extract_to_file import ExtractToFileTool


# ============================================================================
# HELPERS
# ============================================================================


def _fake_sandbox(tmp_path: Path):
    """Sandbox minimale qui résout vers tmp_path."""

    class _Sandbox:
        root = tmp_path

        def resolve(self, path: str) -> Path:
            return (tmp_path / path).resolve()

    return _Sandbox()


def _tool_with_sandbox(tmp_path: Path) -> ExtractToFileTool:
    """ExtractToFileTool avec sandbox injectée."""

    class _Ctx:
        sandbox = _fake_sandbox(tmp_path)
        registry = None
        workspace_root = None

    return ExtractToFileTool(context=_Ctx())  # type: ignore[arg-type]


def _fake_llm_response(text: str):
    """Crée un faux objet response compatible avec le tool."""
    resp = MagicMock()
    resp.text = text
    return resp


def _fake_llm(text: str):
    """Faux LLM qui retourne une réponse fixe."""
    llm = MagicMock()
    llm.build_request = MagicMock(return_value={"fake": "request"})
    llm.complete = AsyncMock(return_value=_fake_llm_response(text))
    return llm


# ============================================================================
# SANDBOX MANQUANT
# ============================================================================


class TestSandboxMissing:
    @pytest.mark.asyncio
    async def test_no_sandbox(self):
        tool = ExtractToFileTool(context=None)
        tool.llm = _fake_llm("x = 1\n")
        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )
        assert result.success is False
        assert result.error is not None
        assert "sandbox" in result.error.lower()


# ============================================================================
# VALIDATION ARGS
# ============================================================================


class TestArgsValidation:
    @pytest.mark.asyncio
    async def test_invalid_args_missing_source(self, tmp_path):
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("x = 1\n")
        result = await tool.run(
            target="b.py",
            instructions="extract",
        )
        assert result.success is False
        assert result.error is not None
        assert "Invalid arguments" in result.error

    @pytest.mark.asyncio
    async def test_same_source_target_rejected(self, tmp_path):
        (tmp_path / "same.py").write_text("x = 1\n")
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("x = 1\n")
        result = await tool.run(
            source="same.py",
            target="same.py",
            instructions="extract",
        )
        assert result.success is False
        assert result.error is not None
        assert "Invalid arguments" in result.error


# ============================================================================
# FICHIER SOURCE
# ============================================================================


class TestSourceValidation:
    @pytest.mark.asyncio
    async def test_source_missing(self, tmp_path):
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("x = 1\n")
        result = await tool.run(
            source="missing.py",
            target="b.py",
            instructions="extract",
        )
        assert result.success is False
        assert result.error is not None
        assert "does not exist" in result.error

    @pytest.mark.asyncio
    async def test_source_is_directory(self, tmp_path):
        (tmp_path / "subdir").mkdir()
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("x = 1\n")
        result = await tool.run(
            source="subdir",
            target="b.py",
            instructions="extract",
        )
        assert result.success is False
        assert result.error is not None
        assert "not a file" in result.error


# ============================================================================
# FICHIER TARGET
# ============================================================================


class TestTargetValidation:
    @pytest.mark.asyncio
    async def test_target_already_exists(self, tmp_path):
        (tmp_path / "source.py").write_text("class Foo: pass\n")
        (tmp_path / "target.py").write_text("# already here\n")
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("class Foo: pass\n")
        result = await tool.run(
            source="source.py",
            target="target.py",
            instructions="extract Foo",
        )
        assert result.success is False
        assert result.error is not None
        assert "already exists" in result.error


# ============================================================================
# LLM MANQUANT
# ============================================================================


class TestLlmMissing:
    @pytest.mark.asyncio
    async def test_no_llm(self, tmp_path):
        (tmp_path / "source.py").write_text("x = 1\n")
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = None
        result = await tool.run(
            source="source.py",
            target="target.py",
            instructions="extract",
        )
        assert result.success is False
        assert result.error is not None
        assert "LLM is not configured" in result.error


# ============================================================================
# SUCCÈS
# ============================================================================


class TestSuccess:
    @pytest.mark.asyncio
    async def test_simple_extraction(self, tmp_path):
        source_content = (
            "from dataclasses import dataclass\n\n"
            "@dataclass\n"
            "class User:\n"
            "    email: str\n"
        )
        (tmp_path / "monolith.py").write_text(source_content)

        # Le LLM retourne le contenu extrait (avec trailing newline)
        llm_output = (
            "from dataclasses import dataclass\n\n"
            "@dataclass\n"
            "class User:\n"
            "    email: str\n"
        )
        # Le tool normalise via .strip() → pas de trailing newline
        expected_output = (
            "from dataclasses import dataclass\n\n"
            "@dataclass\n"
            "class User:\n"
            "    email: str"
        )
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="monolith.py",
            target="models.py",
            instructions="the User class",
        )

        assert result.success is True
        assert result.output == expected_output
        assert result.metadata["source"] == "monolith.py"
        assert result.metadata["target"] == "models.py"
        assert result.metadata["operation"] == "extract"
        assert result.metadata["changed"] is True

    @pytest.mark.asyncio
    async def test_strips_markdown_fences(self, tmp_path):
        (tmp_path / "a.py").write_text("class Foo:\n    pass\n")

        llm_output = "```python\nclass Foo:\n    pass\n```"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract Foo",
        )

        assert result.success is True
        assert result.output == "class Foo:\n    pass"

    @pytest.mark.asyncio
    async def test_strips_crlf(self, tmp_path):
        (tmp_path / "a.py").write_text("class Foo:\n    pass\n")

        llm_output = "class Foo:\r\n    pass\r\n"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract Foo",
        )

        assert result.success is True
        assert result.output == "class Foo:\n    pass"

    @pytest.mark.asyncio
    async def test_strips_fence_with_python_tag(self, tmp_path):
        """Régression : ```python\\ncode``` → ne doit PAS laisser 'python'."""
        (tmp_path / "a.py").write_text("class Foo:\n    pass\n")

        llm_output = "```python\nclass Foo:\n    pass\n```"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract Foo",
        )

        assert result.success is True
        assert result.output is not None
        assert not result.output.startswith("python")
        assert result.output == "class Foo:\n    pass"

    @pytest.mark.asyncio
    async def test_strips_fence_without_tag(self, tmp_path):
        """Fence sans tag : ```\\ncode``` → code."""
        (tmp_path / "a.py").write_text("class Foo:\n    pass\n")

        llm_output = "```\nclass Foo:\n    pass\n```"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract Foo",
        )

        assert result.success is True
        assert result.output == "class Foo:\n    pass"

    @pytest.mark.asyncio
    async def test_preserves_legit_python_word_in_code(self, tmp_path):
        """
        Régression : 'python' comme identifiant légitime doit être
        conservé.
        """
        (tmp_path / "a.py").write_text("x = 1\n")

        llm_output = "```\npython = 'lang'\nprint(python)\n```"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is True
        assert result.output is not None
        assert "python = 'lang'" in result.output

    @pytest.mark.asyncio
    async def test_strips_leading_python_tag_no_fence(self, tmp_path):
        """Régression LLM : 'python\\nfrom ...' sans fence → doit nettoyer."""
        (tmp_path / "a.py").write_text("x = 1\n")

        # Simulation exacte du LLM deepseek-coder-v2
        llm_output = "python\nfrom dataclasses import dataclass\n\n@dataclass\nclass User:\n    email: str\n"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is True
        assert result.output is not None
        assert result.output.startswith("from dataclasses")
        assert not result.output.startswith("python")

    @pytest.mark.asyncio
    async def test_strips_leading_bash_tag_no_fence(self, tmp_path):
        """Idem pour bash, avec contenu Python valide."""
        (tmp_path / "a.py").write_text("x = 1\ny = 2\n")

        # Contenu Python valide avec plusieurs lignes
        llm_output = "bash\nx = 1\ny = 2\n"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is True
        assert result.output is not None
        assert result.output == "x = 1\ny = 2"

    @pytest.mark.asyncio
    async def test_preserves_python_as_first_line_code(self, tmp_path):
        """Régression : 'python = 1' comme 1ère ligne doit être conservé."""
        (tmp_path / "a.py").write_text("x = 1\n")

        llm_output = "python = 'lang'\nprint(python)\n"
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm(llm_output)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is True
        assert result.output is not None
        assert result.output.startswith("python = 'lang'")


# ============================================================================
# ÉCHECS LLM
# ============================================================================


class TestLlmFailures:
    @pytest.mark.asyncio
    async def test_llm_raises_exception(self, tmp_path):
        (tmp_path / "a.py").write_text("class Foo: pass\n")

        llm = MagicMock()
        llm.build_request = MagicMock(return_value={})
        llm.complete = AsyncMock(side_effect=RuntimeError("boom"))

        tool = _tool_with_sandbox(tmp_path)
        tool.llm = llm

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is False
        assert result.error is not None
        assert "LLM error" in result.error

    @pytest.mark.asyncio
    async def test_empty_response(self, tmp_path):
        (tmp_path / "a.py").write_text("class Foo: pass\n")
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("")

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is False
        assert result.error is not None
        assert "empty" in result.error.lower()

    @pytest.mark.asyncio
    async def test_response_too_short(self, tmp_path):
        (tmp_path / "a.py").write_text("class Foo: pass\n")
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("x\n")  # 2 chars < MIN_CONTENT_LENGTH

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is False
        assert result.error is not None
        assert "too short" in result.error.lower()

    @pytest.mark.asyncio
    async def test_invalid_python_syntax(self, tmp_path):
        (tmp_path / "a.py").write_text("class Foo: pass\n")
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("def broken(: return")  # syntax error

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
        )

        assert result.success is False
        assert result.error is not None
        assert "not valid Python" in result.error

    @pytest.mark.asyncio
    async def test_content_too_long(self, tmp_path):
        (tmp_path / "a.py").write_text("class Foo: pass\n")
        tool = _tool_with_sandbox(tmp_path)
        tool.llm = _fake_llm("x = 1\n" * 1000)

        result = await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract",
            max_output=100,
        )

        assert result.success is False
        assert result.error is not None
        assert "too long" in result.error.lower()

    @pytest.mark.asyncio
    async def test_non_python_skips_syntax_check(self, tmp_path):
        """Pour un langage non-Python, pas de validation de syntaxe."""
        (tmp_path / "a.js").write_text("function foo() {}")
        tool = _tool_with_sandbox(tmp_path)
        # Contenu qui n'est PAS du Python valide
        tool.llm = _fake_llm("function bar() { return 42; }")

        result = await tool.run(
            source="a.js",
            target="b.js",
            instructions="extract bar",
            language="javascript",
        )

        assert result.success is True
        assert result.output == "function bar() { return 42; }"


# ============================================================================
# PROMPT INTÉGRATION
# ============================================================================


class TestPromptIntegration:
    @pytest.mark.asyncio
    async def test_prompt_includes_source_content(self, tmp_path):
        source_content = "class Foo:\n    pass\n"
        (tmp_path / "a.py").write_text(source_content)

        llm = MagicMock()
        llm.build_request = MagicMock(return_value={})
        llm.complete = AsyncMock(
            return_value=_fake_llm_response("class Foo:\n    pass\n")
        )

        tool = _tool_with_sandbox(tmp_path)
        tool.llm = llm

        await tool.run(
            source="a.py",
            target="b.py",
            instructions="extract Foo",
        )

        # Vérifier que le prompt contient bien le source
        call_kwargs = llm.build_request.call_args.kwargs
        messages = call_kwargs["messages"]
        user_content = messages[0]["content"]
        assert "class Foo" in user_content
        assert "a.py" in user_content
        assert "b.py" in user_content
