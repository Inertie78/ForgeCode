# tests/tools/ast/tool/test_extractors/test_symbol_finder.py

from forgecode.tools.ast.tool.extractors.symbol_finder import find_symbol


class TestMissingSymbol:
    def test_no_symbol_key(self):
        r = find_symbol("x = 1\n", {})
        assert r["success"] is False
        assert "symbol" in r["error"]

    def test_empty_symbol(self):
        r = find_symbol("x = 1\n", {"symbol": ""})
        assert r["success"] is False


class TestFunction:
    def test_find_function_def(self):
        code = "def foo():\n    pass\n"
        r = find_symbol(code, {"symbol": "foo"})
        assert r["output"]["found"] is True
        assert r["output"]["line"] == 1
        assert "def foo" in r["output"]["content"]

    def test_function_not_found(self):
        code = "def foo():\n    pass\n"
        r = find_symbol(code, {"symbol": "bar"})
        assert r["output"]["found"] is False
        assert r["output"]["line"] is None


class TestClass:
    def test_find_class(self):
        code = "class MyClass:\n    pass\n"
        r = find_symbol(code, {"symbol": "MyClass"})
        assert r["output"]["found"] is True
        assert r["output"]["line"] == 1

    def test_find_class_with_base(self):
        code = "class Child(Base):\n    pass\n"
        r = find_symbol(code, {"symbol": "Child"})
        assert r["output"]["found"] is True


class TestVariable:
    def test_find_assignment(self):
        code = "x = 1\ny = 2\n"
        r = find_symbol(code, {"symbol": "y"})
        assert r["output"]["found"] is True
        assert r["output"]["line"] == 2

    def test_find_self_attribute(self):
        code = (
            "class C:\n"
            "    def __init__(self):\n"
            "        self.value = 1\n"
        )
        r = find_symbol(code, {"symbol": "value"})
        assert r["output"]["found"] is True


class TestFormatting:
    def test_formatted_when_found(self):
        code = "def foo():\n    pass\n"
        r = find_symbol(code, {"symbol": "foo", "path": "test.py"})
        assert "foo" in r["formatted"]
        assert "line 1" in r["formatted"]

    def test_formatted_when_not_found(self):
        r = find_symbol("x = 1\n", {"symbol": "bar"})
        assert "not found" in r["formatted"]


class TestTargetMetadata:
    def test_file_name_in_output(self):
        r = find_symbol("def foo():\n    pass\n", {
            "symbol": "foo",
            "path": "mymodule.py",
        })
        assert r["output"]["file"] == "mymodule.py"
