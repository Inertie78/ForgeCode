# tests/agents/specialized/reviewer/test_prompt_builder.py

from forgecode.agents.specialized.reviewer.prompt_builder import (
    build_user_prompt,
    truncate_content,
)


class TestBuildUserPrompt:
    def test_contains_all_sections(self):
        r = build_user_prompt(
            step_type="edit",
            tool_name="edit_file",
            user_input="fix bug",
            review_content="content here",
        )
        assert "Step type: edit" in r
        assert "Tool used: edit_file" in r
        assert "fix bug" in r
        assert "content here" in r
        assert "IMPORTANT" in r

    def test_none_user_input(self):
        r = build_user_prompt(
            step_type="edit",
            tool_name="edit_file",
            user_input=None,
            review_content="x",
        )
        assert "None" in r  # repr None dans la f-string
        assert "IMPORTANT" in r

    def test_empty_content(self):
        r = build_user_prompt(
            step_type="edit",
            tool_name="edit_file",
            user_input="",
            review_content="",
        )
        assert isinstance(r, str)
        assert "IMPORTANT" in r

    def test_json_format_instruction(self):
        r = build_user_prompt("read", "read_file", "x", "y")
        assert '"approve": true/false' in r
        assert '"issues"' in r


class TestTruncateContent:
    def test_short_content_unchanged(self):
        content = "x" * 100
        assert truncate_content(content, 4000) == content

    def test_exact_length_unchanged(self):
        content = "x" * 4000
        assert truncate_content(content, 4000) == content

    def test_long_content_truncated(self):
        content = "x" * 5000
        result = truncate_content(content, 4000)
        assert len(result) > 4000  # 4000 + suffix
        assert result.startswith("x" * 4000)
        assert "content truncated" in result

    def test_empty_content(self):
        assert truncate_content("", 4000) == ""

    def test_zero_max(self):
        result = truncate_content("hello", 0)
        assert "content truncated" in result
