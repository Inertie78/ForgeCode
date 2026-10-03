# tests/tools/patch/generate_patch_from_instructions/test_diff_generator.py

from forgecode.tools.patch.generate_patch_from_instructions.diff_generator import (
    generate_diff,
)


class TestGenerateDiff:
    def test_simple_change(self):
        old = "def f():\n    return 1\n"
        new = "def f():\n    return 2\n"
        diff = generate_diff("f.py", old, new)
        assert "--- f.py" in diff
        assert "+++ f.py" in diff
        assert "-    return 1" in diff
        assert "+    return 2" in diff

    def test_no_change(self):
        code = "def f():\n    pass\n"
        assert generate_diff("f.py", code, code) == ""

    def test_crlf_normalized(self):
        old = "def f():\r\n    return 1\r\n"
        new = "def f():\n    return 2\n"
        diff = generate_diff("f.py", old, new)
        assert "return 1" in diff
        assert "return 2" in diff
