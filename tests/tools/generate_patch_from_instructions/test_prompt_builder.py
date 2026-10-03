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
        assert "expert code refactoring assistant" in p
        assert "ONLY the complete new file content" in p
        assert "No explanations" in p

    def test_custom_language(self):
        p = build_system_prompt("javascript")
        assert "Language: javascript" in p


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
        assert "File: src/main.py" in p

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

    def test_contains_language_fence(self):
        p = build_user_prompt(
            path="f.py",
            old_code="x",
            instructions="y",
            language="python",
        )
        assert "```python" in p
        assert "```" in p

    def test_contains_final_instruction(self):
        p = build_user_prompt(
            path="f.py",
            old_code="x",
            instructions="y",
            language="python",
        )
        assert "Return ONLY the complete new file content" in p

    def test_empty_code_still_valid(self):
        p = build_user_prompt(
            path="f.py",
            old_code="",
            instructions="create a function",
            language="python",
        )
        assert "create a function" in p

    def test_custom_language_in_fence(self):
        p = build_user_prompt(
            path="f.js",
            old_code="var x = 1;",
            instructions="y",
            language="javascript",
        )
        assert "```javascript" in p
