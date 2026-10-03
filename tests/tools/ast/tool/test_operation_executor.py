# tests/tools/ast/tool/test_operation_executor.py

from unittest.mock import MagicMock

from forgecode.tools.ast.tool.operation_executor import execute_operation

from .conftest import FakeLogger


def _make_ops():
    return MagicMock()


class TestUnknownOperation:
    def test_returns_error(self):
        ops = _make_ops()
        logger = FakeLogger()

        result = execute_operation(
            ops,
            "unknown_op",
            "code",
            {},
            None,
            {},
            extract_functions_fn=lambda o, t: None,
            find_symbol_fn=lambda o, t: None,
            context=None,
            logger=logger,
        )
        assert "error" in result
        assert "Unknown operation" in result["error"]


class TestKnownOperations:
    def test_rename_symbol(self):
        ops = _make_ops()
        ops.rename_symbol.return_value = "renamed"
        logger = FakeLogger()

        result = execute_operation(
            ops,
            "rename_symbol",
            "def foo(): pass",
            {"old_name": "foo", "new_name": "bar"},
            None,
            {},
            extract_functions_fn=lambda o, t: None,
            find_symbol_fn=lambda o, t: None,
            context=None,
            logger=logger,
        )
        assert result == "renamed"


class TestExceptionHandling:
    def test_operation_raises(self):
        ops = _make_ops()
        ops.rename_symbol.side_effect = ValueError("boom")
        logger = FakeLogger()

        result = execute_operation(
            ops,
            "rename_symbol",
            "code",
            {},
            None,
            {},
            extract_functions_fn=lambda o, t: None,
            find_symbol_fn=lambda o, t: None,
            context=None,
            logger=logger,
        )
        assert "error" in result
        assert "boom" in result["error"]
        assert len(logger.exceptions) == 1


class TestCodeMapperNotDispatched:
    """Vérifie que code_mapper n'est PAS dans le dispatch."""

    def test_code_mapper_returns_unknown(self):
        ops = _make_ops()
        logger = FakeLogger()

        result = execute_operation(
            ops,
            "code_mapper",
            "code",
            {},
            None,
            {},
            extract_functions_fn=lambda o, t: None,
            find_symbol_fn=lambda o, t: None,
            context=None,
            logger=logger,
        )
        # code_mapper est géré en amont, donc ici c'est "unknown"
        assert "error" in result
