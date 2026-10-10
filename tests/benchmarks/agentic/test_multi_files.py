# tests/benchmarks/agentic/test_multi_files.py

"""Tests du support multi-fichiers (sandbox + workflow_orch)."""

from __future__ import annotations

from pathlib import Path

from forgecode.benchmarks.agentic.workflow_orch import (
    find_all_files_in_workspace,
    _format_multi_files_for_scoring,
)


# ============================================================================
# find_all_files_in_workspace
# ============================================================================


class TestFindAllFilesInWorkspace:
    def test_empty_workspace(self, tmp_path: Path):
        files = find_all_files_in_workspace(tmp_path)
        assert not files

    def test_workspace_does_not_exist(self, tmp_path: Path):
        missing = tmp_path / "missing"
        files = find_all_files_in_workspace(missing)
        assert not files

    def test_single_file(self, tmp_path: Path):
        (tmp_path / "solution.py").write_text("x = 1\n")
        files = find_all_files_in_workspace(tmp_path)
        assert files == {"solution.py": "x = 1\n"}

    def test_multiple_files(self, tmp_path: Path):
        (tmp_path / "models.py").write_text("class User: pass\n")
        (tmp_path / "utils.py").write_text("def clean(s): return s\n")
        (tmp_path / "main.py").write_text("from models import User\n")
        files = find_all_files_in_workspace(tmp_path)
        assert set(files.keys()) == {"models.py", "utils.py", "main.py"}
        assert "class User" in files["models.py"]

    def test_ignores_non_py_files(self, tmp_path: Path):
        (tmp_path / "models.py").write_text("x = 1\n")
        (tmp_path / "README.md").write_text("# Doc\n")
        (tmp_path / "data.json").write_text("{}\n")
        files = find_all_files_in_workspace(tmp_path)
        assert files == {"models.py": "x = 1\n"}

    def test_ignores_subdirectories(self, tmp_path: Path):
        (tmp_path / "models.py").write_text("x = 1\n")
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        (subdir / "nested.py").write_text("y = 2\n")
        files = find_all_files_in_workspace(tmp_path)
        # Non récursif : nested.py n'est pas inclus
        assert files == {"models.py": "x = 1\n"}

    def test_skips_empty_files(self, tmp_path: Path):
        (tmp_path / "models.py").write_text("x = 1\n")
        (tmp_path / "empty.py").write_text("")
        files = find_all_files_in_workspace(tmp_path)
        assert "empty.py" not in files


# ============================================================================
# _format_multi_files_for_scoring
# ============================================================================


class TestFormatMultiFiles:
    def test_single_file(self):
        result = _format_multi_files_for_scoring({"a.py": "x = 1"})
        assert "# === a.py ===" in result
        assert "x = 1" in result

    def test_multiple_files_sorted(self):
        files = {
            "utils.py": "def clean(s): return s",
            "models.py": "class User: pass",
            "main.py": "from models import User",
        }
        result = _format_multi_files_for_scoring(files)
        # Vérifier l'ordre alphabétique
        idx_main = result.index("# === main.py ===")
        idx_models = result.index("# === models.py ===")
        idx_utils = result.index("# === utils.py ===")
        assert idx_main < idx_models < idx_utils

    def test_empty_dict(self):
        result = _format_multi_files_for_scoring({})
        assert result == ""

    def test_preserves_content(self):
        files = {"a.py": "line1\nline2\n"}
        result = _format_multi_files_for_scoring(files)
        assert "line1\nline2" in result
