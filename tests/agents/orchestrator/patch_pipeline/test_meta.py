# tests/agents/orchestrator/patch_pipeline/test_meta.py

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils


class TestNewMeta:
    def test_all_keys_present(self):
        m = meta_utils.new_meta()
        expected = {
            "timeline", "patches", "reviews", "patch_diff",
            "path", "resolved_path", "backup_path",
            "rollback_success", "rollback_error", "last_error",
            "source_hash", "actual_source_hash",
            "target_hash", "actual_target_hash",
        }
        assert expected.issubset(m.keys())

    def test_timeline_is_empty_list(self):
        m = meta_utils.new_meta()
        assert m["timeline"] == []

    def test_isolation_between_calls(self):
        m1 = meta_utils.new_meta()
        m2 = meta_utils.new_meta()
        m1["timeline"].append("x")
        assert m2["timeline"] == []


class TestRecord:
    def test_appends_to_timeline(self):
        m = meta_utils.new_meta()
        meta_utils.record(m, "step1")
        meta_utils.record(m, "step2")
        assert m["timeline"] == ["step1", "step2"]

    def test_creates_timeline_if_missing(self):
        m = {}
        meta_utils.record(m, "step1")
        assert m["timeline"] == ["step1"]


class TestSetError:
    def test_sets_last_error(self):
        m = meta_utils.new_meta()
        meta_utils.set_error(m, "boom")
        assert m["last_error"] == "boom"

    def test_with_timeline(self):
        m = meta_utils.new_meta()
        meta_utils.set_error(m, "boom", "Error happened")
        assert m["last_error"] == "boom"
        assert "Error happened" in m["timeline"]

    def test_without_timeline(self):
        m = meta_utils.new_meta()
        meta_utils.set_error(m, "boom")
        assert m["timeline"] == []
