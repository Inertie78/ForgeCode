# tests/tools/ast/tool/test_code_mapper/test_mapper.py

from pathlib import Path

from forgecode.tools.ast.tool.code_mapper.mapper import code_mapper

from ..conftest import FakeLogger


class TestDirectoryMapping:
    def test_directory(self, tmp_path: Path):
        (tmp_path / "test.py").write_text("def foo(): pass\n")
        logger = FakeLogger()

        r = code_mapper(str(tmp_path), logger)
        assert r["success"] is True
        assert len(r["output"]) == 1


class TestFileMapping:
    def test_file(self, tmp_path: Path):
        f = tmp_path / "test.py"
        f.write_text("def foo(): pass\nclass Bar: pass\n")
        logger = FakeLogger()

        r = code_mapper(str(f), logger)
        assert r["success"] is True
        assert "output" in r
        assert len(r["output"]["functions"]) == 1
        assert len(r["output"]["classes"]) == 1

    def test_file_formatted(self, tmp_path: Path):
        f = tmp_path / "test.py"
        f.write_text("def foo(): pass\n")
        logger = FakeLogger()

        r = code_mapper(str(f), logger)
        assert "test.py" in r["formatted"]
        assert "foo" in r["formatted"]


class TestNotFound:
    def test_nonexistent_path(self, tmp_path: Path):
        logger = FakeLogger()
        r = code_mapper(str(tmp_path / "nope"), logger)
        assert r["success"] is False
        assert "not found" in r["error"].lower()
