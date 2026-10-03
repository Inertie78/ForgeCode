# tests/agents/specialized/debugger/test_models.py

from forgecode.agents.specialized.debugger.models import (
    invalid_result,
    valid_no_fix_result,
    validate_debugger_output,
)


class TestInvalidResult:
    def test_default(self):
        r = invalid_result("boom")
        assert r["valid"] is False
        assert r["fix_required"] is True
        assert r["fix_applied"] is False
        assert r["suggested_fix"] == ""
        assert r["error"] == "boom"

    def test_with_raw_output(self):
        r = invalid_result("boom", raw_output="raw")
        assert r["raw_output"] == "raw"

    def test_raw_output_truncated(self):
        r = invalid_result("boom", raw_output="x" * 5000)
        assert len(r["raw_output"]) == 4000


class TestValidNoFixResult:
    def test_all_fields(self):
        r = valid_no_fix_result()
        assert r["valid"] is True
        assert r["fix_required"] is False
        assert r["fix_applied"] is False
        assert r["suggested_fix"] == ""
        assert r["error"] is None


class TestValidateDebuggerOutput:
    def test_non_dict(self):
        r = validate_debugger_output("not a dict")
        assert r["valid"] is False
        assert "non-object" in r["error"]

    def test_missing_fix_required(self):
        r = validate_debugger_output({})
        assert r["valid"] is False
        assert "fix_required" in r["error"]

    def test_fix_required_not_bool(self):
        r = validate_debugger_output({"fix_required": "yes"})
        assert r["valid"] is False

    def test_suggested_fix_not_str(self):
        r = validate_debugger_output({
            "fix_required": True,
            "suggested_fix": 42,
        })
        assert r["valid"] is False

    def test_suggested_fix_none_becomes_empty(self):
        r = validate_debugger_output({
            "fix_required": True,
            "suggested_fix": None,
        })
        assert r["valid"] is True
        assert r["suggested_fix"] == ""

    def test_fix_applied_not_bool(self):
        r = validate_debugger_output({
            "fix_required": True,
            "fix_applied": "yes",
        })
        assert r["valid"] is False

    def test_valid_full(self):
        r = validate_debugger_output({
            "fix_required": True,
            "fix_applied": False,
            "suggested_fix": "do X",
        })
        assert r["valid"] is True
        assert r["fix_required"] is True
        assert r["suggested_fix"] == "do X"
        assert r["error"] is None

    def test_valid_minimal(self):
        r = validate_debugger_output({"fix_required": False})
        assert r["valid"] is True
        assert r["fix_applied"] is False
        assert r["suggested_fix"] == ""
