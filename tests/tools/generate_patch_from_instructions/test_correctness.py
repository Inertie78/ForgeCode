# tests/tools/patch/generate_patch_from_instructions/test_correctness.py

from forgecode.tools.patch.generate_patch_from_instructions.correctness import (
    is_code_already_correct,
)


class TestInvalidInput:
    def test_empty_code(self):
        assert is_code_already_correct("", "add docstring") is False

    def test_none_code(self):
        assert is_code_already_correct(None, "add docstring") is False

    def test_empty_instructions(self):
        assert is_code_already_correct("def f(): pass", "") is False

    def test_none_instructions(self):
        assert is_code_already_correct("def f(): pass", None) is False

    def test_syntax_error(self):
        assert is_code_already_correct("def f(:", "add docstring") is False


class TestDocstringCheck:
    def test_docstring_already_present(self):
        code = 'def f():\n    """docstring"""\n    pass\n'
        assert is_code_already_correct(code, "add a docstring") is True

    def test_docstring_with_single_quotes(self):
        code = "def f():\n    '''docstring'''\n    pass\n"
        assert is_code_already_correct(code, "add documentation") is True

    def test_no_docstring(self):
        code = "def f():\n    pass\n"
        assert is_code_already_correct(code, "add a docstring") is False

    def test_docstring_not_requested(self):
        code = 'def f():\n    """docstring"""\n    pass\n'
        assert is_code_already_correct(code, "add logging") is False


class TestEdgeCaseCheck:
    def test_negative_guard(self):
        code = "def f(n):\n    if n < 0:\n        return 0\n    return n\n"
        assert is_code_already_correct(code, "ensure edge cases") is True

    def test_raise_present(self):
        code = "def f(x):\n    raise ValueError('bad')\n"
        assert is_code_already_correct(code, "ensure edge cases") is True

    def test_type_check_present(self):
        code = "def f(x):\n    if not isinstance(x, int):\n        return 0\n    return x\n"
        assert is_code_already_correct(code, "ensure edge cases") is True

    def test_no_edge_cases(self):
        code = "def f(x):\n    return x\n"
        assert is_code_already_correct(code, "ensure edge cases") is False


class TestRobustnessCheck:
    def test_multiple_indicators(self):
        code = (
            "def f(n):\n"
            "    if n < 0:\n"
            "        raise ValueError('neg')\n"
            "    if not isinstance(n, int):\n"
            "        raise TypeError('type')\n"
            "    return n\n"
        )
        assert is_code_already_correct(code, "handle all cases") is True

    def test_not_enough_indicators(self):
        code = "def f(n):\n    if n < 0:\n        return 0\n    return n\n"
        assert is_code_already_correct(code, "handle all cases") is False


class TestFixErrorsCheck:
    def test_valid_syntax(self):
        code = "def f():\n    return 1\n"
        assert is_code_already_correct(code, "fix errors") is True

    def test_invalid_syntax(self):
        # Le code est invalide → déjà détecté en amont
        code = "def f(:\n    pass\n"
        assert is_code_already_correct(code, "fix errors") is False
