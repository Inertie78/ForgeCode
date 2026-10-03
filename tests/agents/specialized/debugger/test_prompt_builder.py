# tests/agents/specialized/debugger/test_prompt_builder.py

from forgecode.agents.specialized.debugger.prompt_builder import build_user_prompt


class TestBuildUserPrompt:
    def test_contains_all_sections(self):
        r = build_user_prompt(
            user_input="fix the bug",
            last_result="error occurred",
            verdict={"verdict": "reject"},
        )
        assert "fix the bug" in r
        assert "error occurred" in r
        assert '"verdict": "reject"' in r
        assert "IMPORTANT" in r

    def test_none_values(self):
        r = build_user_prompt(None, None, {})
        assert isinstance(r, str)
        assert "IMPORTANT" in r

    def test_verdict_serialized_as_json(self):
        r = build_user_prompt("", "", {"a": 1, "b": "x"})
        assert '"a": 1' in r
        assert '"b": "x"' in r
