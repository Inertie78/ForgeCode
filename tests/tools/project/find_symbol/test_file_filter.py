# tests/tools/project/find_symbol/test_file_filter.py

from __future__ import annotations

from pathlib import Path

from forgecode.tools.project.find_symbol.file_filter import (
    has_valid_extension,
    is_ignored,
    should_process_file,
)


# ---------------------------------------------------------------------------
# has_valid_extension
# ---------------------------------------------------------------------------


def test_has_valid_extension_ok(tmp_path: Path):
    f = tmp_path / "test.py"
    assert has_valid_extension(f, {".py"}) is True


def test_has_valid_extension_no(tmp_path: Path):
    f = tmp_path / "test.js"
    assert has_valid_extension(f, {".py"}) is False


def test_has_valid_extension_case_insensitive(tmp_path: Path):
    f = tmp_path / "test.PY"
    assert has_valid_extension(f, {".py"}) is True


def test_has_valid_extension_empty_set(tmp_path: Path):
    f = tmp_path / "test.py"
    assert has_valid_extension(f, set()) is False


# ---------------------------------------------------------------------------
# is_ignored — LE BUG FIX
# ---------------------------------------------------------------------------


def test_is_ignored_file_directly_named(tmp_path: Path):
    """Un fichier qui s'appelle comme un dossier ignoré doit être ignoré."""
    f = tmp_path / "build"
    assert is_ignored(f, tmp_path) is True


def test_is_ignored_in_git_dir(tmp_path: Path):
    """Un fichier dans .git/ doit être ignoré (BUG FIX)."""
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    f = git_dir / "config"
    assert is_ignored(f, tmp_path) is True


def test_is_ignored_in_pycache(tmp_path: Path):
    """Un fichier dans __pycache__/ doit être ignoré (BUG FIX)."""
    cache_dir = tmp_path / "__pycache__"
    cache_dir.mkdir()
    f = cache_dir / "module.py"
    assert is_ignored(f, tmp_path) is True


def test_is_ignored_nested_deep(tmp_path: Path):
    """Un fichier profondément imbriqué dans un dossier ignoré."""
    deep = tmp_path / "src" / "node_modules" / "pkg" / "lib"
    deep.mkdir(parents=True)
    f = deep / "index.py"
    assert is_ignored(f, tmp_path) is True


def test_is_not_ignored_normal_file(tmp_path: Path):
    """Un fichier normal ne doit PAS être ignoré."""
    f = tmp_path / "main.py"
    assert is_ignored(f, tmp_path) is False


def test_is_not_ignored_in_normal_subdir(tmp_path: Path):
    """Un fichier dans un sous-dossier normal."""
    sub = tmp_path / "src"
    sub.mkdir()
    f = sub / "main.py"
    assert is_ignored(f, tmp_path) is False


def test_is_ignored_outside_root(tmp_path: Path):
    """Un chemin hors de root doit être considéré comme ignoré."""
    other = Path("/tmp/elsewhere")
    assert is_ignored(other, tmp_path) is True


# ---------------------------------------------------------------------------
# should_process_file
# ---------------------------------------------------------------------------


def test_should_process_valid_python(tmp_path: Path):
    f = tmp_path / "main.py"
    f.write_text("x = 1")
    assert should_process_file(f, tmp_path, {".py"}) is True


def test_should_process_skip_directory(tmp_path: Path):
    d = tmp_path / "subdir"
    d.mkdir()
    assert should_process_file(d, tmp_path, {".py"}) is False


def test_should_process_skip_ignored(tmp_path: Path):
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    f = git_dir / "config.py"
    f.write_text("x = 1")
    assert should_process_file(f, tmp_path, {".py"}) is False


def test_should_process_skip_wrong_extension(tmp_path: Path):
    f = tmp_path / "README.md"
    f.write_text("# doc")
    assert should_process_file(f, tmp_path, {".py"}) is False
