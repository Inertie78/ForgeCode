# tests/agents/orchestrator/test_metadata.py (nouveau)

from forgecode.agents.orchestrator.metadata import merge_meta, new_meta


class TestNewMeta:
    def test_returns_clean_dict(self):
        meta = new_meta()
        assert meta["timeline"] == []
        assert meta["rollback"] is False
        assert meta["retry_count"] == 0
        assert meta["last_tool"] is None


class TestMergeMeta:
    def test_extends_lists(self):
        base = {"timeline": ["a"]}
        merge_meta(base, {"timeline": ["b", "c"]})
        assert base["timeline"] == ["a", "b", "c"]

    def test_replaces_list_if_base_not_a_list(self):
        base = {"timeline": "not a list"}
        merge_meta(base, {"timeline": ["a"]})
        assert base["timeline"] == ["a"]

    def test_rollback_is_cumulative_or(self):
        base = {"rollback": True}
        merge_meta(base, {"rollback": False})
        assert base["rollback"] is True  # ne repasse pas à False

    def test_rollback_first_time(self):
        base = {"rollback": False}
        merge_meta(base, {"rollback": True})
        assert base["rollback"] is True

    def test_debugger_fix_applied_is_cumulative_or(self):
        base = {"debugger_fix_applied": True}
        merge_meta(base, {"debugger_fix_applied": False})
        assert base["debugger_fix_applied"] is True

    def test_errors_detected_is_sum(self):
        base = {"errors_detected": 2}
        merge_meta(base, {"errors_detected": 3})
        assert base["errors_detected"] == 5

    def test_retry_count_is_sum(self):
        base = {"retry_count": 1}
        merge_meta(base, {"retry_count": 2})
        assert base["retry_count"] == 3

    def test_other_scalars_are_replaced(self):
        base = {"patch_diff": "old"}
        merge_meta(base, {"patch_diff": "new"})
        assert base["patch_diff"] == "new"

    def test_unknown_key_is_ignored(self):
        base = {"timeline": []}
        merge_meta(base, {"unknown_key": "value"})
        assert "unknown_key" not in base

    def test_wrong_type_is_ignored(self):
        base = {"retry_count": 1}
        merge_meta(base, {"retry_count": "not an int"})
        assert base["retry_count"] == 1

    def test_returns_same_base_object(self):
        base = {"timeline": []}
        result = merge_meta(base, {"timeline": [1]})
        assert result is base

    def test_last_tool_accepts_str(self):
        base = {"last_tool": None}
        merge_meta(base, {"last_tool": "read_file"})
        assert base["last_tool"] == "read_file"

    def test_last_tool_accepts_none(self):
        base = {"last_tool": "read_file"}
        merge_meta(base, {"last_tool": None})
        assert base["last_tool"] is None
