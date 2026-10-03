# tests/agents/orchestrator/patch_pipeline/test_patch_normalizer.py

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.patch_pipeline.patch_normalizer import (
    normalize_patch_paths,
)


class TestPassthrough:
    def test_none_workspace_returns_unchanged(self):
        patch = "--- a.py\n+++ a.py\n@@\n-x\n+y\n"
        assert normalize_patch_paths(patch, None) == patch

    def test_empty_patch(self, tmp_path: Path):
        assert normalize_patch_paths("", tmp_path) == ""

    def test_whitespace_patch(self, tmp_path: Path):
        assert normalize_patch_paths("   \n", tmp_path) == "   \n"


class TestRelativePaths:
    def test_simple_relative(self, tmp_path: Path):
        patch = "--- target.py\n+++ target.py\n@@\n-a\n+b\n"
        result = normalize_patch_paths(patch, tmp_path)
        assert "--- target.py" in result
        assert "+++ target.py" in result

    def test_strips_workspace_name_prefix(self, tmp_path: Path):
        ws_name = tmp_path.name
        patch = f"--- {ws_name}/target.py\n+++ {ws_name}/target.py\n"
        result = normalize_patch_paths(patch, tmp_path)
        assert "--- target.py" in result
        assert f"{ws_name}/" not in result


class TestAbsolutePaths:
    def test_absolute_inside_workspace_becomes_relative(self, tmp_path: Path):
        target = tmp_path / "target.py"
        patch = f"--- {target}\n+++ {target}\n"
        result = normalize_patch_paths(patch, tmp_path)
        assert "--- target.py" in result
        assert "+++ target.py" in result
        assert str(tmp_path) not in result

    def test_absolute_outside_workspace_raises(self, tmp_path: Path):
        outside = Path("/etc/passwd")
        patch = f"--- {outside}\n+++ {outside}\n"
        with pytest.raises(ValueError, match="outside the workspace"):
            normalize_patch_paths(patch, tmp_path)


class TestDevNull:
    def test_dev_null_preserved(self, tmp_path: Path):
        patch = "--- /dev/null\n+++ target.py\n"
        result = normalize_patch_paths(patch, tmp_path)
        assert "--- /dev/null" in result

    def test_dev_null_on_plus_side(self, tmp_path: Path):
        patch = "--- target.py\n+++ /dev/null\n"
        result = normalize_patch_paths(patch, tmp_path)
        assert "+++ /dev/null" in result


class TestSuffixes:
    def test_timestamp_suffix_preserved(self, tmp_path: Path):
        patch = "--- target.py\t2024-01-01 12:00:00\n+++ target.py\t2024-01-01 12:00:01\n"
        result = normalize_patch_paths(patch, tmp_path)
        assert "\t2024-01-01 12:00:00" in result
        assert "\t2024-01-01 12:00:01" in result


class TestInvalidInput:
    def test_non_string_raises(self, tmp_path: Path):
        with pytest.raises(TypeError):
            normalize_patch_paths(None, tmp_path)  # type: ignore[arg-type]

    def test_non_diff_lines_kept(self, tmp_path: Path):
        patch = "diff --git a/x b/x\n@@ -1 +1 @@\n-old\n+new\n"
        result = normalize_patch_paths(patch, tmp_path)
        assert "diff --git a/x b/x" in result
        assert "@@ -1 +1 @@" in result
        assert "-old" in result
        assert "+new" in result


class TestNewlinePreservation:
    def test_no_trailing_newline(self, tmp_path: Path):
        patch = "--- target.py\n+++ target.py"
        result = normalize_patch_paths(patch, tmp_path)
        assert result.endswith("+++ target.py")
