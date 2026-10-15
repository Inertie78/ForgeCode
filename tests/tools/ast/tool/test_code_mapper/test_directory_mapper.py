# tests/tools/ast/tool/test_code_mapper/test_directory_mapper.py

from pathlib import Path

from forgecode.tools.ast.tool.code_mapper.directory_mapper import (
    _should_skip_file,
    map_directory,
)

from ..conftest import FakeLogger


class TestShouldSkipFile:
    def test_python_file_kept(self, tmp_path: Path):
        assert _should_skip_file(tmp_path / "test.py") is False

    def test_markdown_kept(self, tmp_path: Path):
        assert _should_skip_file(tmp_path / "README.md") is False

    def test_binary_skipped(self, tmp_path: Path):
        assert _should_skip_file(tmp_path / "image.png") is True

    def test_hidden_dir_skipped(self, tmp_path: Path):
        assert _should_skip_file(tmp_path / ".git" / "config") is True

    def test_pycache_skipped(self, tmp_path: Path):
        assert _should_skip_file(tmp_path / "__pycache__" / "x.pyc") is True

    def test_node_modules_skipped(self, tmp_path: Path):
        assert _should_skip_file(tmp_path / "node_modules" / "x.js") is True


class TestMapDirectory:
    def test_empty_directory(self, tmp_path: Path):
        logger = FakeLogger()
        r = map_directory(tmp_path, logger)
        assert r["success"] is True
        assert r["output"] == []
        assert "0 files found" in r["formatted"]

    def test_single_python_file(self, tmp_path: Path):
        (tmp_path / "test.py").write_text("def foo(): pass\n")
        logger = FakeLogger()

        r = map_directory(tmp_path, logger)
        assert r["success"] is True
        assert len(r["output"]) == 1
        assert r["output"][0]["file"] == "test.py"

    def test_multiple_files(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("def foo(): pass\n")
        (tmp_path / "b.py").write_text("def bar(): pass\n")
        logger = FakeLogger()

        r = map_directory(tmp_path, logger)
        assert len(r["output"]) == 2

    def test_recursive(self, tmp_path: Path):
        sub = tmp_path / "sub"
        sub.mkdir()
        (tmp_path / "a.py").write_text("def foo(): pass\n")
        (sub / "b.py").write_text("def bar(): pass\n")
        logger = FakeLogger()

        r = map_directory(tmp_path, logger)
        assert len(r["output"]) == 2
        names = {s["file"] for s in r["output"]}
        assert "a.py" in names
        assert "sub/b.py" in names or "sub\\b.py" in names

    def test_skips_hidden_dirs(self, tmp_path: Path):
        hidden = tmp_path / ".hidden"
        hidden.mkdir()
        (tmp_path / "a.py").write_text("def foo(): pass\n")
        (hidden / "b.py").write_text("def bar(): pass\n")
        logger = FakeLogger()

        r = map_directory(tmp_path, logger)
        assert len(r["output"]) == 1

    def test_skips_git(self, tmp_path: Path):
        git = tmp_path / ".git"
        git.mkdir()
        (tmp_path / "a.py").write_text("def foo(): pass\n")
        (git / "config.py").write_text("x = 1\n")
        logger = FakeLogger()

        r = map_directory(tmp_path, logger)
        assert len(r["output"]) == 1

    def test_formatted_output(self, tmp_path: Path):
        (tmp_path / "test.py").write_text("def foo(): pass\n")
        logger = FakeLogger()

        r = map_directory(tmp_path, logger)
        assert "test.py" in r["formatted"]
        assert "1 files found" in r["formatted"] or "1 files" in r["formatted"]

    def test_limits_display_to_10_files(self, tmp_path: Path):
        for i in range(15):
            (tmp_path / f"file{i:02d}.py").write_text("def foo(): pass\n")
        logger = FakeLogger()

        r = map_directory(tmp_path, logger)
        assert len(r["output"]) == 15
        assert "more files" in r["formatted"]


class TestReadErrors:
    def test_unreadable_file_skipped(self, tmp_path: Path):
        bad = tmp_path / "bad.py"
        bad.write_bytes(b"\xff\xfe\x00")  # UTF-16 BOM non décodable proprement
        (tmp_path / "good.py").write_text("def foo(): pass\n")
        logger = FakeLogger()

        # Ne devrait pas crasher
        r = map_directory(tmp_path, logger)
        assert r["success"] is True
