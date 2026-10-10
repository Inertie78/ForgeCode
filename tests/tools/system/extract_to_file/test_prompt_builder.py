# tests/tools/system/extract_to_file/test_prompt_builder.py

"""Tests du prompt builder extract_to_file."""

from __future__ import annotations

from forgecode.tools.system.extract_to_file.prompt_builder import (
    build_system_prompt,
    build_user_prompt,
)


# ============================================================================
# SYSTEM PROMPT
# ============================================================================


class TestSystemPrompt:
    def test_contains_language(self):
        prompt = build_system_prompt("python")
        assert "python" in prompt

    def test_contains_extraction_rules(self):
        prompt = build_system_prompt("python")
        assert "EXTRACT" in prompt.upper()
        assert "SOURCE" in prompt.upper()
        assert "TARGET" in prompt.upper()

    def test_contains_example(self):
        prompt = build_system_prompt("python")
        assert "class User" in prompt
        assert "models.py" in prompt

    def test_contains_warning_about_scope(self):
        """Le prompt doit explicitement dire de NE PAS tout inclure."""
        prompt = build_system_prompt("python")
        # Il doit y avoir un contre-exemple
        assert "NOT" in prompt or "do NOT" in prompt

    def test_forbids_markdown_fences(self):
        prompt = build_system_prompt("python")
        assert "Markdown fences" in prompt or "```" in prompt

    def test_custom_language(self):
        prompt = build_system_prompt("javascript")
        assert "javascript" in prompt


# ============================================================================
# USER PROMPT
# ============================================================================


class TestUserPrompt:
    def test_contains_source_path(self):
        prompt = build_user_prompt(
            source="monolith.py",
            target="models.py",
            source_content="class Foo: pass",
            instructions="the Foo class",
        )
        assert "monolith.py" in prompt

    def test_contains_target_path(self):
        prompt = build_user_prompt(
            source="a.py",
            target="models.py",
            source_content="",
            instructions="extract",
        )
        assert "models.py" in prompt

    def test_contains_instructions(self):
        prompt = build_user_prompt(
            source="a.py",
            target="b.py",
            source_content="",
            instructions="the User and Order classes",
        )
        assert "the User and Order classes" in prompt

    def test_contains_source_content(self):
        content = "class Foo:\n    def bar(self):\n        return 42"
        prompt = build_user_prompt(
            source="a.py",
            target="b.py",
            source_content=content,
            instructions="extract Foo",
        )
        assert content in prompt

    def test_ends_with_production_instruction(self):
        prompt = build_user_prompt(
            source="a.py",
            target="b.py",
            source_content="",
            instructions="extract",
        )
        # La fin doit demander explicitement de produire le contenu
        assert "produce" in prompt.lower() or "COMPLETE" in prompt
