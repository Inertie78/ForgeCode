# tests/agents/specialized/debugger/test_sanitizer.py

from forgecode.agents.specialized.debugger.sanitizer import sanitize_llm_output


class TestSanitizeLlmOutput:
    def test_none(self):
        assert sanitize_llm_output(None) == ""

    def test_non_string(self):
        assert sanitize_llm_output(42) == ""

    def test_empty(self):
        assert sanitize_llm_output("") == ""

    def test_strips_whitespace(self):
        assert sanitize_llm_output("  hello  ") == "hello"

    def test_removes_im_end(self):
        assert sanitize_llm_output("hello<|im_end|>") == "hello"

    def test_removes_im_start(self):
        assert sanitize_llm_output("<|im_start|>hello") == "hello"

    def test_removes_endoftext(self):
        assert sanitize_llm_output("hello<|endoftext|>") == "hello"

    def test_removes_multiple_tokens(self):
        r = sanitize_llm_output("<|im_start|>hello<|im_end|>")
        assert r == "hello"

    def test_strips_json_fence(self):
        r = sanitize_llm_output('```json\n{"a":1}\n```')
        assert r == '{"a":1}'

    def test_strips_plain_fence(self):
        r = sanitize_llm_output('```\n{"a":1}\n```')
        assert r == '{"a":1}'

    def test_no_fence_untouched(self):
        assert sanitize_llm_output('{"a":1}') == '{"a":1}'
