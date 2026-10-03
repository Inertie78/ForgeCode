# tests/agents/specialized/reviewer/test_signals.py

from forgecode.agents.specialized.reviewer.signals import (
    detect_auto_approve_signal,
    parse_last_result,
)


class TestParseLastResult:
    def test_valid_dict(self):
        assert parse_last_result('{"a": 1}') == {"a": 1}

    def test_invalid_json(self):
        assert parse_last_result("not json") is None

    def test_json_list(self):
        assert parse_last_result("[1, 2]") is None

    def test_non_string(self):
        assert parse_last_result(42) is None


class TestPatchAccepted:
    def test_patch_accepted(self):
        r = detect_auto_approve_signal("PATCH ACCEPTED - all good")
        assert r is not None
        assert "PATCH ACCEPTED" in r


class TestDeleteFile:
    def test_file_not_found(self):
        r = detect_auto_approve_signal(
            '{"success": false, "error": "File not found: x.py"}'
        )
        assert r is not None

    def test_file_deleted(self):
        r = detect_auto_approve_signal(
            '{"success": true, "message": "File deleted"}'
        )
        assert r is not None


class TestProjectTools:
    def test_summarize(self):
        r = detect_auto_approve_signal('{"output": {"total_files": 5}}')
        assert r is not None

    def test_dependencies(self):
        r = detect_auto_approve_signal('{"output": {"dependencies": []}}')
        assert r is not None

    def test_architecture(self):
        r = detect_auto_approve_signal('{"output": {"architecture": {}}}')
        assert r is not None

    def test_symbol(self):
        r = detect_auto_approve_signal('{"output": {"symbol": "foo"}}')
        assert r is not None


class TestFileCreation:
    def test_write_file(self):
        r = detect_auto_approve_signal(
            '{"success": true, "message": "File written"}'
        )
        assert r is not None

    def test_directory_created(self):
        r = detect_auto_approve_signal(
            '{"success": true, "message": "Directory created"}'
        )
        assert r is not None


class TestNoSignal:
    def test_empty(self):
        assert detect_auto_approve_signal("") is None

    def test_unrelated(self):
        assert detect_auto_approve_signal('{"success": true}') is None

    def test_invalid(self):
        assert detect_auto_approve_signal("random text") is None
