# tests/agents/orchestrator/patch_pipeline/test_applier_result_interpreter.py

from dataclasses import dataclass, field
from typing import Any

from forgecode.agents.orchestrator.patch_pipeline.applier.result_interpreter import (
    interpret_apply_result,
)


@dataclass
class FakeResult:
    success: bool = True
    error: Any = None
    output: Any = None


class TestBoolResult:
    def test_true(self):
        assert interpret_apply_result(True) is None

    def test_false(self):
        assert interpret_apply_result(False) == "Patch application returned False"


class TestObjectResult:
    def test_success(self):
        assert interpret_apply_result(FakeResult(success=True)) is None

    def test_failure_with_error(self):
        result = FakeResult(success=False, error="boom")
        assert interpret_apply_result(result) == "boom"

    def test_failure_with_stderr(self):
        result = FakeResult(
            success=False,
            output={"stderr": "stderr message"},
        )
        assert interpret_apply_result(result) == "stderr message"

    def test_failure_without_error(self):
        result = FakeResult(success=False, error=None)
        assert interpret_apply_result(result) == "Unknown patch application error"


class TestDictResult:
    def test_success(self):
        assert interpret_apply_result({"success": True}) is None

    def test_failure_with_error(self):
        assert interpret_apply_result({
            "success": False,
            "error": "boom",
        }) == "boom"

    def test_failure_with_stderr(self):
        assert interpret_apply_result({
            "success": False,
            "output": {"stderr": "stderr message"},
        }) == "stderr message"


class TestNoneResult:
    def test_none_is_success(self):
        assert interpret_apply_result(None) is None


class TestInvalidResult:
    def test_string(self):
        result = interpret_apply_result("garbage")
        assert result is not None
        assert "Invalid" in result

    def test_int(self):
        result = interpret_apply_result(42)
        assert result is not None
        assert "Invalid" in result
