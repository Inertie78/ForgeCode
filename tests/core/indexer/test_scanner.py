# tests/core/indexer/test_scanner.py

"""Tests for ``ProjectScanner``."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.core.indexer import ProjectScanner, ScannedFile


# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────

def _write(path: Path, content: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ─────────────────────────────────────────────────────────────────────
# Empty project
# ─────────────────────────────────────────────────────────────────────

def test_scan_empty_project_returns_empty_list(tmp_path: Path) -> None:
    scanner = ProjectScanner(str(tmp_path))
    assert scanner.scan() == []


# ─────────────────────────────────────────────────────────────────────
# Two Python files
# ─────────────────────────────────────────────────────────────────────

def test_scan_two_python_files(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "x = 1\n")
    _write(tmp_path / "sub" / "b.py", "y = 2\n")

    files = ProjectScanner(str(tmp_path)).scan()

    paths = sorted(f.path for f in files)
    assert paths == ["a.py", "sub/b.py"]
    assert all(f.language == "python" for f in files)
    assert all(f.extension == ".py" for f in files)
    assert all(f.size_bytes > 0 for f in files)
    assert all(isinstance(f, ScannedFile) for f in files)


# ─────────────────────────────────────────────────────────────────────
# Unsupported extensions are filtered out
# ─────────────────────────────────────────────────────────────────────

def test_scan_ignores_unsupported_extensions(tmp_path: Path) -> None:
    _write(tmp_path / "keep.py", "x = 1\n")
    _write(tmp_path / "skip.txt", "nope\n")
    _write(tmp_path / "skip.md", "# nope\n")
    _write(tmp_path / "skip.json", "{}\n")

    files = ProjectScanner(str(tmp_path)).scan()

    assert [f.path for f in files] == ["keep.py"]


# ─────────────────────────────────────────────────────────────────────
# FileScanner-level ignore dirs are inherited
# ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "ignored_dir",
    [".git", "__pycache__", "node_modules", ".venv", "build"],
)
def test_scan_ignores_known_dirs(tmp_path: Path, ignored_dir: str) -> None:
    _write(tmp_path / "keep.py", "x = 1\n")
    _write(tmp_path / ignored_dir / "ghost.py", "nope = 1\n")

    files = ProjectScanner(str(tmp_path)).scan()

    assert [f.path for f in files] == ["keep.py"]


# ─────────────────────────────────────────────────────────────────────
# Language detection
# ─────────────────────────────────────────────────────────────────────

def test_scan_detects_language(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "")
    _write(tmp_path / "b.ts", "")
    _write(tmp_path / "c.rs", "")

    files = {f.path: f.language for f in ProjectScanner(str(tmp_path)).scan()}

    assert files == {
        "a.py": "python",
        "b.ts": "typescript",
        "c.rs": "rust",
    }


# ─────────────────────────────────────────────────────────────────────
# Immutability
# ─────────────────────────────────────────────────────────────────────

def test_scanned_file_is_frozen(tmp_path: Path) -> None:
    _write(tmp_path / "a.py", "x = 1\n")
    (scanned,) = ProjectScanner(str(tmp_path)).scan()

    with pytest.raises(Exception):  # FrozenInstanceError is dataclasses.FrozenInstanceError
        scanned.size_bytes = 0  # type: ignore[misc]
