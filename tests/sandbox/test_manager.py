# tests/sandbox/test_manager.py

"""Tests for forgecode.sandbox.manager.SandboxManager."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.core.exceptions import SandboxError
from forgecode.sandbox.manager import SandboxManager


@pytest.fixture
def sandbox(tmp_path: Path) -> SandboxManager:
    return SandboxManager(str(tmp_path))


# ---------------------------------------------------------------------------
# Nominal resolution
# ---------------------------------------------------------------------------
class TestNominalResolution:
    def test_relative_path_resolves_inside_root(self, sandbox, tmp_path):
        target = sandbox.resolve("foo.py")
        assert target == (tmp_path / "foo.py").resolve()

    def test_relative_path_in_subdir(self, sandbox, tmp_path):
        target = sandbox.resolve("src/foo.py")
        assert target == (tmp_path / "src" / "foo.py").resolve()

    def test_absolute_path_inside_root_accepted(self, sandbox, tmp_path):
        target = sandbox.resolve(str(tmp_path / "foo.py"))
        assert target == (tmp_path / "foo.py").resolve()


# ---------------------------------------------------------------------------
# Traversal / escape
# ---------------------------------------------------------------------------
class TestEscapePrevention:
    def test_absolute_path_outside_root_rejected(self, sandbox):
        with pytest.raises(SandboxError, match="outside sandbox"):
            sandbox.resolve("/etc/passwd")

    def test_dotdot_traversal_rejected(self, sandbox):
        with pytest.raises(SandboxError, match="traversal"):
            sandbox.resolve("../etc/passwd")

    def test_empty_path_rejected(self, sandbox):
        with pytest.raises(SandboxError, match="Empty path"):
            sandbox.resolve("")


# ---------------------------------------------------------------------------
# Double-prefix (root name repeated in path)
# ---------------------------------------------------------------------------
class TestDoublePrefix:
    def test_double_prefix_rejected(self, tmp_path):
        root = tmp_path / "workspace"
        root.mkdir()
        sandbox = SandboxManager(str(root))
        with pytest.raises(SandboxError, match="starts with 'workspace/"):
            sandbox.resolve("workspace/foo.py")

    def test_first_segment_equal_to_root_name_rejected(self, tmp_path):
        root = tmp_path / "foo"
        root.mkdir()
        sandbox = SandboxManager(str(root))
        with pytest.raises(SandboxError, match="starts with 'foo/"):
            sandbox.resolve("foo/bar.py")


# ---------------------------------------------------------------------------
# Protected directories — must reject exact segment match
# ---------------------------------------------------------------------------
class TestProtectedDirsRejected:
    @pytest.mark.parametrize(
        "path",
        [".git/config", ".env", "config/settings.toml"],
    )
    def test_protected_dir_rejected(self, sandbox, path):
        with pytest.raises(SandboxError, match="protected"):
            sandbox.resolve(path)


# ---------------------------------------------------------------------------
# Protected dirs — non-regression: look-alike names must be ALLOWED
# (bug fix 0.5: match by segment, not by prefix)
# ---------------------------------------------------------------------------
class TestProtectedDirsLookAlikesAllowed:
    def test_configuration_not_treated_as_config(self, sandbox):
        target = sandbox.resolve("configuration/foo.py")
        assert target.name == "foo.py"

    def test_gitignore_not_treated_as_git(self, sandbox):
        target = sandbox.resolve(".gitignore")
        assert target.name == ".gitignore"

    def test_envrc_not_treated_as_env(self, sandbox):
        target = sandbox.resolve(".envrc")
        assert target.name == ".envrc"

    def test_config_suffix_not_treated_as_config(self, sandbox):
        target = sandbox.resolve("configX/foo.py")
        assert target.name == "foo.py"

    def test_git_suffix_not_treated_as_git(self, sandbox):
        target = sandbox.resolve(".gitX/foo.py")
        assert target.name == "foo.py"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
class TestHelpers:
    def test_exists_true(self, sandbox, tmp_path):
        (tmp_path / "foo.py").write_text("x")
        assert sandbox.exists("foo.py") is True

    def test_exists_false(self, sandbox):
        assert sandbox.exists("missing.py") is False

    def test_is_file_true(self, sandbox, tmp_path):
        (tmp_path / "foo.py").write_text("x")
        assert sandbox.is_file("foo.py") is True

    def test_is_dir_true(self, sandbox, tmp_path):
        (tmp_path / "sub").mkdir()
        assert sandbox.is_dir("sub") is True
