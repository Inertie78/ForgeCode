# tests/tools/patch/generate_patch_from_instructions/test_result_builder.py

from forgecode.tools.patch.generate_patch_from_instructions.result_builder import (
    build_patch_result,
)


class TestInvalidTypes:
    def test_old_not_str(self):
        r = build_patch_result("f.py", "python", 42, "code")  # type: ignore
        assert r.success is False

    def test_new_not_str(self):
        r = build_patch_result("f.py", "python", "code", 42)  # type: ignore
        assert r.success is False


class TestNoChange:
    def test_identical(self):
        code = "def f():\n    pass\n"
        r = build_patch_result("f.py", "python", code, code)
        assert r.success is True
        assert r.metadata["changed"] is False
        assert r.metadata["source_hash"] == r.metadata["target_hash"]


class TestChangeSuccess:
    def test_simple(self):
        old = "def f():\n    return 1\n"
        new = "def f():\n    return 2\n"
        r = build_patch_result("f.py", "python", old, new)
        assert r.success is True
        assert r.metadata["changed"] is True
        assert r.metadata["patch"] is not None
        assert "return 2" in r.metadata["patch"]
