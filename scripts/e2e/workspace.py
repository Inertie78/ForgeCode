# scripts/e2e/workspace.py

"""Workspace lifecycle for E2E tests.

Responsible for:
- Cleaning controlled files between tests.
- Recreating the fixture `hello.py` from hardcoded content (idempotent).
- Copying the fixture into the workspace.
- Initializing an isolated git repo for the git_* tools.
- Providing cleanup at the end of the run.

Order of operations is critical (see reset()):
    git reset --hard    # may delete untracked files
    write fixture       # survives the reset
    copy to workspace   # survives the reset
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from e2e.config import (
    HELLO_FIXTURE,
    HELLO_FIXTURE_CONTENT,
    HELLO_FILE,
    WORKSPACE,
)

CONTROLLED_FILES = ("test.txt",)
# Include 'workspace' and 'tests' to clean up pollution from
# previous buggy runs (double-prefix: workspace/workspace/).
CONTROLLED_DIRS = ("src", "__pycache__", "tests", "workspace")


class WorkspaceManager:
    """Manage the E2E workspace lifecycle."""

    def prepare(self) -> None:
        """Create the workspace and run an initial reset."""
        WORKSPACE.mkdir(parents=True, exist_ok=True)
        HELLO_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        self.reset()

    def reset(self) -> None:
        """Reset the workspace to its reference state.

        Order is critical:
            1. Clean controlled files/dirs.
            2. Clean Python artifacts.
            3. Init/reset git (may delete untracked files).
            4. Rewrite the fixture.
            5. Copy fixture to workspace.
            6. Create conftest.py.

        Steps 4-6 MUST come after step 3 because `git reset --hard`
        deletes untracked files (including hello.py and conftest.py).
        """
        WORKSPACE.mkdir(parents=True, exist_ok=True)

        # 1. Clean controlled files
        for filename in CONTROLLED_FILES:
            path = WORKSPACE / filename
            if path.is_file() or path.is_symlink():
                path.unlink()

        for dirname in CONTROLLED_DIRS:
            path = WORKSPACE / dirname
            if path.is_dir():
                shutil.rmtree(path)
            elif path.exists() or path.is_symlink():
                path.unlink()

        # 2. Clean Python artifacts
        for pycache in WORKSPACE.rglob("__pycache__"):
            if pycache.is_dir():
                shutil.rmtree(pycache, ignore_errors=True)
        for pyc in WORKSPACE.rglob("*.pyc"):
            pyc.unlink(missing_ok=True)

        # 3. Init/reset git BEFORE writing the fixture
        self._init_git()

        # 4. Rewrite the fixture (idempotent)
        HELLO_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        HELLO_FIXTURE.write_text(HELLO_FIXTURE_CONTENT, encoding="utf-8")

        # 5. Copy fixture into the workspace
        shutil.copy2(HELLO_FIXTURE, HELLO_FILE)

        # 6. Create conftest.py (for pytest sys.path)
        conftest = WORKSPACE / "conftest.py"
        if not conftest.exists():
            conftest.write_text(
                "# Auto-généré par test_forgecode_automated.py\n"
                "# Force pytest à ajouter la racine au sys.path.\n",
                encoding="utf-8",
            )

    def cleanup(self) -> None:
        """Reset the workspace (idempotent cleanup)."""
        try:
            self.reset()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Git helpers
    # ------------------------------------------------------------------

    def _init_git(self) -> None:
        git_dir = WORKSPACE / ".git"
        if git_dir.is_dir():
            self._reset_git()
            return
        self._create_git()

    def _reset_git(self) -> None:
        subprocess.run(
            ["git", "-C", str(WORKSPACE), "reset", "--hard", "--quiet"],
            capture_output=True,
        )

    def _create_git(self) -> None:
        base_cmd = ["git", "-C", str(WORKSPACE)]
        subprocess.run(base_cmd + ["init", "--quiet"], capture_output=True)
        subprocess.run(
            base_cmd + ["config", "user.email", "forgecode-test@local"],
            capture_output=True,
        )
        subprocess.run(
            base_cmd + ["config", "user.name", "ForgeCode Test"],
            capture_output=True,
        )
        subprocess.run(base_cmd + ["add", "-A"], capture_output=True)
        subprocess.run(
            base_cmd + ["commit", "--quiet", "--no-gpg-sign", "-m", "initial"],
            capture_output=True,
        )
