# tests/tools/patch/generate_patch_from_instructions/test_fragment_applier.py

"""Tests for fragment_applier."""

from forgecode.tools.patch.generate_patch_from_instructions.fragment_applier import (
    apply_fragment,
)


OLD_CODE = '''"""Module."""
import os


def hello():
    """Say hello."""
    print("hello")


if __name__ == "__main__":
    hello()
'''


def test_apply_new_function():
    fragment = 'def new_func():\n    """Doc."""\n    return 42\n'
    result = apply_fragment(OLD_CODE, fragment)
    assert result is not None
    assert "new_func" in result
    assert "def hello" in result  # original preserved


def test_apply_replacement_function():
    fragment = 'def hello():\n    """Say hello (updated)."""\n    print("hi")\n'
    result = apply_fragment(OLD_CODE, fragment)
    assert result is not None
    assert 'print("hi")' in result
    assert 'print("hello")' not in result


def test_apply_new_class():
    fragment = 'class Foo:\n    """Doc."""\n    pass\n'
    result = apply_fragment(OLD_CODE, fragment)
    assert result is not None
    assert "class Foo" in result


def test_apply_empty_fragment():
    assert apply_fragment(OLD_CODE, "") is None


def test_apply_empty_code():
    assert apply_fragment("", "def foo():\n    pass\n") is None


def test_apply_indented_block_unsupported():
    fragment = '    if True:\n        return 1\n'
    # Indented blocks are not supported yet -> None
    assert apply_fragment(OLD_CODE, fragment) is None
