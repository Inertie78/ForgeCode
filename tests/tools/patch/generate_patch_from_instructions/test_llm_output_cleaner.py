# tests/tools/patch/generate_patch_from_instructions/test_llm_output_cleaner.py

from __future__ import annotations

import ast

from forgecode.tools.patch.generate_patch_from_instructions.llm_output_cleaner import (
    clean_llm_output,
)


def _assert_valid_python(code: str) -> None:
    """Vérifie que le code est du Python valide."""
    assert code.strip(), "Code is empty"
    ast.parse(code)


# ---------------------------------------------------------
# Tests existants (à conserver)
# ---------------------------------------------------------

class TestCleanLlmOutputBasics:
    def test_none_returns_empty(self):
        assert clean_llm_output(None) == ""

    def test_empty_returns_empty(self):
        assert clean_llm_output("") == ""

    def test_plain_code(self):
        code = "def foo():\n    return 42\n"
        result = clean_llm_output(code)
        assert "def foo" in result

    def test_removes_invalid_tokens(self):
        code = "<|im_end|>def foo():\n    return 42\n"
        result = clean_llm_output(code)
        assert "<|im_end|>" not in result
        assert "def foo" in result


# ---------------------------------------------------------
# Tests nouveaux : préservation de la structure
# ---------------------------------------------------------

class TestCleanLlmOutputPreservesStructure:
    def test_extracts_full_code_from_fences(self):
        """Un code complet (avec classe) dans des fences est préservé."""
        raw = (
            "```python\n"
            "import math\n"
            "\n"
            "class Circle:\n"
            "    def __init__(self, radius):\n"
            "        self.radius = radius\n"
            "\n"
            "    def area(self):\n"
            "        return math.pi * self.radius ** 2\n"
            "```\n"
        )
        result = clean_llm_output(raw)
        assert "import math" in result
        assert "class Circle:" in result
        assert "def __init__" in result
        assert "def area" in result
        _assert_valid_python(result)

    def test_strips_trailing_explanations(self):
        """Les explications après le code sont retirées."""
        raw = (
            "```python\n"
            "def foo():\n"
            "    return 42\n"
            "```\n"
            "\n"
            "This function returns 42.\n"
        )
        result = clean_llm_output(raw)
        assert "def foo" in result
        assert "This function returns 42" not in result

    def test_preserves_imports(self):
        """Les imports sont préservés."""
        raw = (
            "```python\n"
            "import os\n"
            "import sys\n"
            "\n"
            "def foo():\n"
            "    return os.getcwd()\n"
            "```\n"
        )
        result = clean_llm_output(raw)
        assert "import os" in result
        assert "import sys" in result

    def test_preserves_class_with_methods(self):
        """Une classe avec plusieurs méthodes est préservée."""
        raw = (
            "```python\n"
            "class Calculator:\n"
            "    def add(self, a, b):\n"
            "        return a + b\n"
            "\n"
            "    def subtract(self, a, b):\n"
            "        return a - b\n"
            "```\n"
        )
        result = clean_llm_output(raw)
        assert "class Calculator:" in result
        assert "def add" in result
        assert "def subtract" in result
        _assert_valid_python(result)

    def test_fallback_without_fences(self):
        """Sans fences, le code brut est utilisé."""
        raw = "def foo():\n    return 42\n"
        result = clean_llm_output(raw)
        assert "def foo" in result

    def test_handles_bare_fences(self):
        """Les fences sans langage sont gérées."""
        raw = "```\ndef foo():\n    return 42\n```\n"
        result = clean_llm_output(raw)
        assert "def foo" in result

    def test_preserves_comments_in_code(self):
        """Les commentaires internes au code sont préservés."""
        raw = (
            "```python\n"
            "# This is a helper function\n"
            "def foo():\n"
            "    return 42\n"
            "```\n"
        )
        result = clean_llm_output(raw)
        assert "# This is a helper function" in result
        assert "def foo" in result

    def test_full_file_with_import_and_class(self):
        """Cas réel : import + classe complète."""
        raw = (
            "Here is the refactored code:\n"
            "\n"
            "```python\n"
            "import math\n"
            "\n"
            "class Circle:\n"
            "    def __init__(self, radius: float):\n"
            "        self.radius = radius\n"
            "\n"
            "    def area(self) -> float:\n"
            "        return math.pi * self.radius ** 2\n"
            "```\n"
            "\n"
            "This class computes the area of a circle.\n"
        )
        result = clean_llm_output(raw)
        assert "import math" in result
        assert "class Circle:" in result
        assert "Here is the refactored code" not in result
        assert "This class computes the area" not in result
        _assert_valid_python(result)

class TestReductionInstructions:
    """looks_like_fragment doit ignorer la taille si l'instruction
    demande une réduction."""

    def test_removes_classes_is_legitimate(self):
        from forgecode.tools.patch.generate_patch_from_instructions.llm_output_cleaner import (
            looks_like_fragment,
        )
        old_code = "class Foo:\n    pass\n" * 200  # 2900 chars
        new_code = "x = 1\n"  # 6 chars
        # SANS instruction de réduction → fragment
        assert looks_like_fragment(new_code, old_code) is True
        # AVEC instruction de réduction → légitime
        assert looks_like_fragment(
            new_code, old_code, "Remove the classes Foo"
        ) is False

    def test_extract_instruction_is_reduction(self):
        from forgecode.tools.patch.generate_patch_from_instructions.llm_output_cleaner import (
            looks_like_fragment,
        )
        old_code = "class A:\n    pass\n" * 100
        new_code = "# empty"
        assert looks_like_fragment(
            new_code, old_code, "Extract the classes to another file"
        ) is False

    def test_french_reduction_keywords(self):
        from forgecode.tools.patch.generate_patch_from_instructions.llm_output_cleaner import (
            looks_like_fragment,
        )
        old_code = "class A:\n    pass\n" * 100
        new_code = "# empty"
        assert looks_like_fragment(
            new_code, old_code, "Supprime les classes inutiles"
        ) is False
        assert looks_like_fragment(
            new_code, old_code, "Retire les fonctions mortes"
        ) is False

    def test_add_instruction_still_detects_fragment(self):
        """Une instruction d'ajout garde la détection stricte."""
        from forgecode.tools.patch.generate_patch_from_instructions.llm_output_cleaner import (
            looks_like_fragment,
        )
        old_code = "class Foo:\n    pass\n" * 100
        new_code = "def tiny():\n    pass\n"
        # Instruction d'ajout → détection normale
        assert looks_like_fragment(
            new_code, old_code, "Add a method multiply"
        ) is True

    def test_no_instruction_keeps_legacy_behavior(self):
        """Sans instruction, comportement historique."""
        from forgecode.tools.patch.generate_patch_from_instructions.llm_output_cleaner import (
            looks_like_fragment,
        )
        old_code = "class Foo:\n    pass\n" * 100
        new_code = "x = 1\n"
        assert looks_like_fragment(new_code, old_code) is True
