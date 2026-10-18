# core/context/file_scanner.py

"""Workspace file scanner.

Excludes build artifacts, VCS metadata, virtual envs, caches, and
test fixtures (the LLM never needs to see the project's own unit
tests; they only pollute the ranking with irrelevant files).
"""

from __future__ import annotations

import os

# Directories never scanned. `tests` is excluded because the LLM
# does not need the project's own unit tests in its context, and
# because test fixtures can shadow real workspace files
# (e.g. workspace/tests/fixtures/hello.py vs workspace/hello.py).
IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    "tests",       # skip the project's own unit tests
    "test",        # some projects use singular
    "fixtures",    # skip any fixtures directory
}

IGNORE_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg",
    ".zip", ".tar", ".gz", ".rar",
    ".db", ".sqlite", ".sqlite3",
    ".pyc", ".pyo",
    ".log",
}


class FileScanner:
    """Recursive workspace scanner with sensible exclusions.

    - Excludes directories in IGNORE_DIRS (VCS, build, tests, fixtures).
    - Excludes hidden files (starting with '.').
    - Excludes binary extensions (images, archives, db, caches).
    - Returns POSIX-style relative paths, sorted for determinism.
    """

    def scan(self, root: str) -> list[str]:
        """Return a sorted list of relative paths to source files."""
        paths: list[str] = []

        for dirpath, dirnames, filenames in os.walk(root, topdown=True):
            # 1. Filter ignored directories (in-place modification)
            dirnames[:] = [
                d
                for d in dirnames
                if d not in IGNORE_DIRS and not d.startswith(".")
            ]

            for filename in filenames:
                # 2. Skip hidden files
                if filename.startswith("."):
                    continue

                # 3. Skip irrelevant extensions
                ext = os.path.splitext(filename)[1].lower()
                if ext in IGNORE_EXT:
                    continue

                # 4. Build POSIX-style relative path
                full_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(full_path, root)
                paths.append(rel_path)

        # Deterministic order (stable across runs, useful for tests)
        paths.sort()
        return paths
