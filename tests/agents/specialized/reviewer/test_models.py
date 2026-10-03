# tests/agents/specialized/reviewer/test_models.py

from forgecode.agents.specialized.reviewer.models import validate_review


class TestNonDict:
    def test_string(self):
        r = validate_review("garbage")
        assert r["approve"] is False
        assert "non-object" in r["issues"][0]

    def test_list_with_values(self):
        r = validate_review(["issue1", "issue2"])
        assert r["approve"] is False
        assert r["issues"] == ["issue1", "issue2"]

    def test_empty_list(self):
        r = validate_review([])
        assert r["approve"] is False
        assert "empty" in r["issues"][0].lower()

    def test_none(self):
        r = validate_review(None)
        assert r["approve"] is False


class TestApprove:
    def test_explicit_true(self):
        r = validate_review({"approve": True})
        assert r["approve"] is True

    def test_explicit_false(self):
        r = validate_review({"approve": False})
        assert r["approve"] is False

    def test_from_score_above_threshold(self):
        r = validate_review({"score": 90})
        assert r["approve"] is True

    def test_from_score_below_threshold(self):
        r = validate_review({"score": 50})
        assert r["approve"] is False

    def test_from_verdict_accept(self):
        r = validate_review({"verdict": "accept"})
        assert r["approve"] is True

    def test_from_verdict_accept_uppercase(self):
        r = validate_review({"verdict": "ACCEPT"})
        assert r["approve"] is True

    def test_from_verdict_reject(self):
        r = validate_review({"verdict": "reject"})
        assert r["approve"] is False

    def test_no_signal(self):
        r = validate_review({})
        assert r["approve"] is False


class TestIssues:
    def test_list_of_strings(self):
        r = validate_review({"approve": True, "issues": ["a", "b"]})
        assert r["issues"] == ["a", "b"]

    def test_string_becomes_list(self):
        r = validate_review({"approve": True, "issues": "single"})
        assert r["issues"] == ["single"]

    def test_empty_strings_filtered(self):
        r = validate_review({"approve": True, "issues": ["a", "", "  "]})
        assert r["issues"] == ["a"]

    def test_from_error_field(self):
        r = validate_review({"approve": False, "error": "boom"})
        assert r["issues"] == ["boom"]

    def test_from_message_field(self):
        r = validate_review({"approve": False, "message": "msg"})
        assert r["issues"] == ["msg"]

    def test_default_issue(self):
        r = validate_review({"approve": True})
        assert r["issues"] == ["ReviewerAgent returned no issues."]
