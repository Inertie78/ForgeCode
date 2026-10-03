# tests/agents/specialized/reviewer/test_step_info.py

from types import SimpleNamespace

from forgecode.agents.specialized.reviewer.step_info import get_step_info

from .conftest import FakeCtx


class TestFromLastStep:
    def test_auto_approve_step_type(self):
        ctx = FakeCtx(last_step={"type": "read", "tool": ""})
        assert get_step_info(ctx) == ("read", "")

    def test_auto_approve_tool(self):
        ctx = FakeCtx(last_step={"type": "unknown", "tool": "read_file"})
        assert get_step_info(ctx) == ("unknown", "read_file")

    def test_unknown_step(self):
        ctx = FakeCtx(last_step={"type": "custom", "tool": "custom_tool"})
        assert get_step_info(ctx) == ("custom", "custom_tool")


class TestFromLastResult:
    def test_matches(self):
        ctx = FakeCtx(last_result='{"success": true, "matches": []}')
        assert get_step_info(ctx) == ("search", "search_in_files")

    def test_files(self):
        ctx = FakeCtx(last_result='{"success": true, "files": []}')
        assert get_step_info(ctx) == ("list", "list_files")

    def test_content(self):
        ctx = FakeCtx(last_result='{"success": true, "content": "x"}')
        assert get_step_info(ctx) == ("read", "read_file")

    def test_total_files(self):
        ctx = FakeCtx(last_result='{"output": {"total_files": 5}}')
        assert get_step_info(ctx) == ("edit", "summarize_project")

    def test_dependencies(self):
        ctx = FakeCtx(last_result='{"output": {"dependencies": []}}')
        assert get_step_info(ctx) == ("edit", "analyze_dependencies")

    def test_architecture(self):
        ctx = FakeCtx(last_result='{"output": {"architecture": {}}}')
        assert get_step_info(ctx) == ("edit", "generate_architecture")

    def test_structure(self):
        ctx = FakeCtx(last_result='{"output": {"structure": {}}}')
        assert get_step_info(ctx) == ("edit", "generate_architecture")

    def test_invalid_json(self):
        ctx = FakeCtx(last_result="not json")
        assert get_step_info(ctx) == ("unknown", "")


class TestFromLastResultEdgeCases:
    """Tests de non-régression du refactoring (tables déclaratives)."""

    def test_matches_with_success_false_does_not_match(self):
        """matches présent mais success != True → ne doit PAS matcher."""
        ctx = FakeCtx(last_result='{"success": false, "matches": []}')
        assert get_step_info(ctx) == ("unknown", "")

    def test_matches_with_success_missing_does_not_match(self):
        """matches présent mais pas de clé success → ne doit PAS matcher."""
        ctx = FakeCtx(last_result='{"matches": []}')
        assert get_step_info(ctx) == ("unknown", "")

    def test_priority_result_key_over_output_key(self):
        """matches (result) doit gagner sur output.total_files."""
        ctx = FakeCtx(
            last_result='{"success": true, "matches": [], "output": {"total_files": 5}}'
        )
        assert get_step_info(ctx) == ("search", "search_in_files")

    def test_output_not_a_dict_is_ignored(self):
        """output=None → traité comme {} sans crash."""
        ctx = FakeCtx(last_result='{"output": null}')
        assert get_step_info(ctx) == ("unknown", "")

    def test_output_is_string_is_ignored(self):
        """output="str" → traité comme {} sans crash."""
        ctx = FakeCtx(last_result='{"output": "not a dict"}')
        assert get_step_info(ctx) == ("unknown", "")


class TestFromUserInput:
    def test_search(self):
        ctx = FakeCtx(user_input="please search for foo")
        assert get_step_info(ctx) == ("search", "search_in_files")

    def test_find(self):
        ctx = FakeCtx(user_input="find the function")
        assert get_step_info(ctx) == ("search", "search_in_files")

    def test_list(self):
        ctx = FakeCtx(user_input="list all files")
        assert get_step_info(ctx) == ("list", "list_files")

    def test_show(self):
        ctx = FakeCtx(user_input="show me the content")
        assert get_step_info(ctx) == ("list", "list_files")

    def test_read(self):
        ctx = FakeCtx(user_input="read the file")
        assert get_step_info(ctx) == ("read", "read_file")

    def test_no_match(self):
        ctx = FakeCtx(user_input="do something")
        assert get_step_info(ctx) == ("unknown", "")


class TestFromMetadata:
    def test_search_in_files(self):
        ctx = FakeCtx(metadata={"last_tool": "search_in_files"})
        assert get_step_info(ctx) == ("search", "search_in_files")

    def test_list_files(self):
        ctx = FakeCtx(metadata={"last_tool": "list_files"})
        assert get_step_info(ctx) == ("list", "list_files")

    def test_read_file(self):
        ctx = FakeCtx(metadata={"last_tool": "read_file"})
        assert get_step_info(ctx) == ("read", "read_file")


class TestPriority:
    def test_last_step_wins(self):
        ctx = FakeCtx(
            last_step={"type": "read", "tool": ""},
            last_result='{"success": true, "matches": []}',
            user_input="search",
        )
        assert get_step_info(ctx) == ("read", "")


class TestDetectorExceptions:
    """Vérifie que get_step_info tolère des ctx malformés (défensif)."""

    def test_metadata_not_a_dict(self):
        ctx = SimpleNamespace(
            last_step=None, last_result="", user_input="", metadata="not a dict"
        )
        assert get_step_info(ctx) == ("unknown", "")

    def test_last_step_not_a_dict(self):
        ctx = SimpleNamespace(
            last_step="not a dict", last_result="", user_input="", metadata={}
        )
        assert get_step_info(ctx) == ("unknown", "")
