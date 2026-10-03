# tests/unit/test_diff_generator.py

from forgecode.tools.ast.diff import DiffGenerator

def test_diff_generator_simple():
    old = "a = 1\nb = 2\n"
    new = "a = 1\nb = 3\n"

    diff = DiffGenerator.generate_diff(old, new)

    assert "-b = 2" in diff
    assert "+b = 3" in diff
    assert "@@" in diff
