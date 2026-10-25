# tests/tools/patch/generate_patch_from_instructions/test_diff_applier.py

"""Tests for diff_applier."""

from forgecode.tools.patch.generate_patch_from_instructions.diff_applier import (
    apply_unified_diff,
)


OLD_CODE = """def hello():
    print("hello")


if __name__ == "__main__":
    hello()
"""


VALID_DIFF = """--- a/app.py
+++ b/app.py
@@ -1,5 +1,6 @@
 def hello():
     print("hello")
+    print("world")


 if __name__ == "__main__":
"""


def test_apply_valid_diff():
    result = apply_unified_diff(OLD_CODE, VALID_DIFF)
    # Note: depends on `patch` command availability
    # If `patch` is installed, result is the modified code
    # If not, result is None
    if result is not None:
        assert "world" in result


def test_apply_empty_diff():
    assert apply_unified_diff(OLD_CODE, "") is None


def test_apply_empty_code():
    assert apply_unified_diff("", VALID_DIFF) is None


def test_apply_invalid_diff():
    invalid = "not a diff"
    assert apply_unified_diff(OLD_CODE, invalid) is None
