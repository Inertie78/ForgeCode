# tests/tools/ast/tool/test_operations_dispatch.py

from unittest.mock import MagicMock

from forgecode.tools.ast.tool.operations_dispatch import (
    _no_code,
    _target_body,
    build_dispatch,
)


class TestHelpers:
    def test_no_code_none(self):
        assert _no_code(None) == ""

    def test_no_code_empty(self):
        assert _no_code("") == ""

    def test_no_code_string(self):
        assert _no_code("x") == "x"

    def test_target_body_missing(self):
        assert _target_body({}) == ""

    def test_target_body_present(self):
        assert _target_body({"new_body": "x"}) == "x"


class TestBuildDispatch:
    def test_contains_all_operations(self):
        ops = MagicMock()
        dispatch = build_dispatch(ops, lambda o, t: None, lambda o, t: None)
        expected = {
            "rename_symbol", "rename_function", "delete_function",
            "insert_code", "insert_after", "replace_body",
            "replace_return_value", "insert_import", "remove_import",
            "replace_assignment", "extract_functions", "find_symbol",
        }
        assert expected.issubset(dispatch.keys())

    def test_does_not_contain_code_mapper(self):
        ops = MagicMock()
        dispatch = build_dispatch(ops, lambda o, t: None, lambda o, t: None)
        assert "code_mapper" not in dispatch

    def test_rename_symbol_calls_ops(self):
        ops = MagicMock()
        ops.rename_symbol.return_value = "renamed"
        dispatch = build_dispatch(ops, lambda o, t: None, lambda o, t: None)

        result = dispatch["rename_symbol"]("old", {"x": 1}, None, {})
        assert result == "renamed"
        ops.rename_symbol.assert_called_once_with("old", {"x": 1})

    def test_insert_code_uses_empty_string_if_none(self):
        ops = MagicMock()
        ops.insert_code.return_value = "ok"
        dispatch = build_dispatch(ops, lambda o, t: None, lambda o, t: None)

        dispatch["insert_code"]("old", {}, None, {})
        ops.insert_code.assert_called_once_with("old", {}, "")

    def test_replace_body_uses_target_body_if_no_code(self):
        ops = MagicMock()
        ops.replace_function_body.return_value = "ok"
        dispatch = build_dispatch(ops, lambda o, t: None, lambda o, t: None)

        dispatch["replace_body"]("old", {"new_body": "body"}, None, {})
        ops.replace_function_body.assert_called_once_with("old", {"new_body": "body"}, "body")

    def test_replace_body_uses_code_if_provided(self):
        ops = MagicMock()
        ops.replace_function_body.return_value = "ok"
        dispatch = build_dispatch(ops, lambda o, t: None, lambda o, t: None)

        dispatch["replace_body"]("old", {"new_body": "target"}, "provided", {})
        ops.replace_function_body.assert_called_once_with("old", {"new_body": "target"}, "provided")

    def test_extract_functions_uses_callback(self):
        ops = MagicMock()
        callback = MagicMock(return_value="extracted")
        dispatch = build_dispatch(ops, callback, lambda o, t: None)

        result = dispatch["extract_functions"]("old", {"x": 1}, None, {})
        assert result == "extracted"
        callback.assert_called_once_with("old", {"x": 1})

    def test_find_symbol_uses_callback(self):
        ops = MagicMock()
        callback = MagicMock(return_value="found")
        dispatch = build_dispatch(ops, lambda o, t: None, callback)

        result = dispatch["find_symbol"]("old", {"symbol": "foo"}, None, {})
        assert result == "found"
        callback.assert_called_once_with("old", {"symbol": "foo"})
