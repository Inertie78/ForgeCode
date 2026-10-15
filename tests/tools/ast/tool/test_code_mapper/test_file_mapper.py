# tests/tools/ast/tool/test_code_mapper/test_file_mapper.py

from pathlib import Path

from forgecode.tools.ast.tool.code_mapper.file_mapper import map_single_file


class TestBasicMapping:
    def test_empty_content(self, tmp_path: Path):
        f = tmp_path / "empty.py"
        r = map_single_file("", f)
        assert r["file"] == "empty.py"
        assert r["functions"] == []
        assert r["classes"] == []
        assert r["imports"] == []
        assert r["total_lines"] == 0

    def test_total_lines(self, tmp_path: Path):
        f = tmp_path / "test.py"
        r = map_single_file("a\nb\nc\n", f)
        assert r["total_lines"] == 3


class TestFunctionsExtraction:
    def test_simple_function(self, tmp_path: Path):
        code = "def foo():\n    pass\n"
        r = map_single_file(code, tmp_path / "x.py")
        assert len(r["functions"]) == 1
        assert r["functions"][0]["name"] == "foo"
        assert r["functions"][0]["line"] == 1
        assert r["functions"][0]["type"] == "function"

    def test_multiple_functions(self, tmp_path: Path):
        code = "def foo():\n    pass\n\ndef bar():\n    pass\n"
        r = map_single_file(code, tmp_path / "x.py")
        assert len(r["functions"]) == 2


class TestClassesExtraction:
    def test_simple_class(self, tmp_path: Path):
        code = "class Foo:\n    pass\n"
        r = map_single_file(code, tmp_path / "x.py")
        assert len(r["classes"]) == 1
        assert r["classes"][0]["name"] == "Foo"

    def test_class_with_base(self, tmp_path: Path):
        code = "class Child(Base):\n    pass\n"
        r = map_single_file(code, tmp_path / "x.py")
        assert r["classes"][0]["name"] == "Child"


class TestImportsExtraction:
    def test_import_statement(self, tmp_path: Path):
        code = "import os\n"
        r = map_single_file(code, tmp_path / "x.py")
        assert len(r["imports"]) == 1
        assert r["imports"][0]["content"] == "import os"

    def test_from_import(self, tmp_path: Path):
        code = "from pathlib import Path\n"
        r = map_single_file(code, tmp_path / "x.py")
        assert len(r["imports"]) == 1
        assert "Path" in r["imports"][0]["content"]


class TestMixedContent:
    def test_full_file(self, tmp_path: Path):
        code = (
            "import os\n"
            "from pathlib import Path\n"
            "\n"
            "def foo():\n"
            "    pass\n"
            "\n"
            "class Bar:\n"
            "    pass\n"
        )
        r = map_single_file(code, tmp_path / "full.py")
        assert len(r["imports"]) == 2
        assert len(r["functions"]) == 1
        assert len(r["classes"]) == 1
