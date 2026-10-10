# tests/tools/patch/apply_patch/conftest.py

from __future__ import annotations

from pathlib import Path

import pytest

# pylint: disable=redefined-outer-name  # fixtures pytest

# ---------------------------------------------------------------------------
# PATCHES DE TEST
# ---------------------------------------------------------------------------


VALID_SIMPLE_PATCH = """\
--- a/hello.py
+++ b/hello.py
@@ -1,2 +1,2 @@
 def greet():
-    return "old"
+    return "new"
"""


VALID_ADD_FILE_PATCH = """\
--- /dev/null
+++ b/new.py
@@ -0,0 +1,2 @@
+def hello():
+    pass
"""


VALID_MULTI_HUNK_PATCH = """\
--- a/multi.py
+++ b/multi.py
@@ -1,2 +1,3 @@
 line1
+inserted
 line2
@@ -10,2 +11,2 @@
-old
+new
 context
"""


INVALID_TOO_SHORT = """\
--- a/file.py
"""


INVALID_MISSING_OLD_HEADER = """\
+++ b/file.py
@@ -1,1 +1,1 @@
-old
+new
"""


INVALID_MISSING_NEW_HEADER = """\
--- a/file.py
@@ -1,1 +1,1 @@
-old
+new
"""


INVALID_BAD_HUNK_HEADER = """\
--- a/file.py
+++ b/file.py
@@ not a real hunk @@
-old
+new
"""


INVALID_COUNT_MISMATCH_OLD = """\
--- a/file.py
+++ b/file.py
@@ -5,5 +1,1 @@
-old
+new
"""


INVALID_COUNT_MISMATCH_NEW = """\
--- a/file.py
+++ b/file.py
@@ -1,1 +5,5 @@
-old
+new
"""


INVALID_MALFORMED_LINE = """\
--- a/file.py
+++ b/file.py
@@ -1,1 +1,1 @@
?weird prefix
"""


INVALID_NO_HUNK = """\
--- a/file.py
+++ b/file.py
@@ malformed @@
"""


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------


@pytest.fixture
def valid_simple_patch() -> str:
    return VALID_SIMPLE_PATCH


@pytest.fixture
def valid_add_file_patch() -> str:
    return VALID_ADD_FILE_PATCH


@pytest.fixture
def valid_multi_hunk_patch() -> str:
    return VALID_MULTI_HUNK_PATCH


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """Crée un faux workspace avec un fichier cible."""
    (tmp_path / "hello.py").write_text(
        'def greet():\n    return "old"\n',
        encoding="utf-8",
    )
    return tmp_path


class FakeSandbox:
    """
    Sandbox minimale pour tester cwd_resolver et ApplyPatchTool.

    Reproduit le comportement attendu :
        - root : Path
        - resolve(path) : retourne un Path sous root
    """

    def __init__(self, root: Path) -> None:
        self.root = root

    def resolve(self, path: str) -> Path:
        candidate = Path(path)

        if candidate.is_absolute():
            resolved = candidate.resolve()
        else:
            resolved = (self.root / candidate).resolve()

        # Vérifie que le chemin reste sous root
        resolved.relative_to(self.root.resolve())
        return resolved


@pytest.fixture
def fake_sandbox(workspace: Path) -> FakeSandbox:
    return FakeSandbox(workspace)


@pytest.fixture
def tool_with_sandbox(fake_sandbox: FakeSandbox):
    """Instancie ApplyPatchTool avec une sandbox factice."""
    from forgecode.tools.patch.apply_patch import ApplyPatchTool

    return ApplyPatchTool(context=FakeContext(fake_sandbox))


class FakeContext:
    """Contexte minimal compatible ToolContextProtocol."""

    def __init__(self, sandbox: FakeSandbox) -> None:
        self.sandbox = sandbox
        self.registry = None
        self.workspace_root = sandbox.root
