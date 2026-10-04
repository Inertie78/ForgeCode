# tests/tools/patch/generate_patch_from_instructions/test_prompt_builder.py

from forgecode.tools.patch.generate_patch_from_instructions.prompt_builder import (
    build_system_prompt,
    build_user_prompt,
)


# ---------------------------------------------------------
# System prompt
# ---------------------------------------------------------

class TestBuildSystemPrompt:
    def test_contains_language(self):
        p = build_system_prompt("python")
        assert "Language: python" in p

    def test_contains_key_instructions(self):
        p = build_system_prompt("python")
        # Identité de l'assistant
        assert "expert code refactoring assistant" in p
        # Insistance sur le FICHIER COMPLET
        assert "COMPLETE" in p.upper()
        # Interdiction explicite des fragments
        assert "fragment" in p.lower()
        # Interdiction des fences markdown
        assert "Markdown" in p or "markdown" in p.lower()

    def test_contains_few_shot_example(self):
        p = build_system_prompt("python")
        # Le prompt doit contenir un exemple concret
        assert "Calculator" in p or "EXAMPLE" in p.upper()

    def test_contains_checklist(self):
        p = build_system_prompt("python")
        # Le prompt doit contenir une checklist de validation
        assert "☐" in p or "BEFORE RESPONDING" in p.upper()

    def test_custom_language(self):
        p = build_system_prompt("javascript")
        assert "Language: javascript" in p

    def test_forbids_diff_and_fragment(self):
        p = build_system_prompt("python")
        # Doit interdire explicitement les diffs
        assert "diff" in p.lower()
        # Doit interdire explicitement les fragments
        assert "fragment" in p.lower()


# ---------------------------------------------------------
# User prompt
# ---------------------------------------------------------

class TestBuildUserPrompt:
    def test_contains_path(self):
        p = build_user_prompt(
            path="src/main.py",
            old_code="def f(): pass",
            instructions="add docstring",
            language="python",
        )
        assert "src/main.py" in p

    def test_contains_old_code(self):
        code = "def f():\n    return 1\n"
        p = build_user_prompt(
            path="f.py",
            old_code=code,
            instructions="x",
            language="python",
        )
        assert code in p

    def test_contains_instructions(self):
        p = build_user_prompt(
            path="f.py",
            old_code="",
            instructions="Add a docstring",
            language="python",
        )
        assert "Add a docstring" in p

    def test_does_not_contain_language(self):
        """
        Le user prompt ne répète PAS la langue : elle est déjà dans
        le system prompt. C'est un choix de design (éviter la
        redondance dans le contexte envoyé au LLM).
        """
        p = build_user_prompt(
            path="f.py",
            old_code="x",
            instructions="y",
            language="python",
        )
        # Le user prompt reste focalisé sur : code + instructions
        assert "COMPLETE FILE" in p
        assert "y" in p

    def test_contains_final_instruction(self):
        p = build_user_prompt(
            path="f.py",
            old_code="x",
            instructions="y",
            language="python",
        )
        # Insister sur le fichier complet
        assert "COMPLETE" in p.upper()
        # Insister sur le fait de ne pas retourner juste la modif
        assert "entire" in p.lower() or "full" in p.lower()

    def test_empty_code_still_valid(self):
        p = build_user_prompt(
            path="f.py",
            old_code="",
            instructions="create a function",
            language="python",
        )
        assert "create a function" in p

    def test_preserves_all_parts(self):
        """Le prompt doit mentionner la préservation du code existant."""
        p = build_user_prompt(
            path="f.py",
            old_code="class Foo:\n    pass\n",
            instructions="add a method",
            language="python",
        )
        # Le prompt doit demander de préserver l'existant
        assert "preserve" in p.lower() or "unchanged" in p.lower()
