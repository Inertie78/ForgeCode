# tests/agents/specialized/debugger/test_verdict_extractor.py

from forgecode.agents.specialized.debugger.verdict_extractor import (
    extract_verdict_from_last_result,
)


class TestExtractVerdict:
    def test_none(self):
        assert extract_verdict_from_last_result(None) is None

    def test_empty_string(self):
        assert extract_verdict_from_last_result("") is None

    def test_invalid_json(self):
        assert extract_verdict_from_last_result("not json") is None

    def test_json_list(self):
        assert extract_verdict_from_last_result("[1,2,3]") is None

    def test_no_error(self):
        assert extract_verdict_from_last_result('{"success": true}') is None

    def test_success_false(self):
        r = extract_verdict_from_last_result('{"success": false}')
        assert r is not None
        assert r["type"] == "execution_error"
        assert r["valid"] is False

    def test_with_error_field(self):
        r = extract_verdict_from_last_result('{"error": "boom"}')
        assert r is not None
        assert r["error"] == "boom"

    def test_with_error_type(self):
        r = extract_verdict_from_last_result(
            '{"error": "x", "error_type": "invalid_ast"}'
        )
        assert r is not None
        assert r["error_type"] == "invalid_ast"
