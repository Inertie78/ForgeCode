# tests/tools/patch/generate_patch_from_instructions/test_llm_output_cleaner.py

from tools.patch.generate_patch_from_instructions.llm_output_cleaner import (
    clean_llm_output,
)


class TestCleanLlmOutput:
    def test_none(self):
        assert clean_llm_output(None) == ""

    def test_empty(self):
        assert clean_llm_output("") == ""

    def test_removes_transport_tokens(self):
        text = "def f():\n    pass<|im_end|>\n"
        r = clean_llm_output(text)
        assert "<|im_end|>" not in r
        assert "def f()" in r

    def test_removes_markdown_fence(self):
        text = "```python\ndef f():\n    pass\n```\n"
        r = clean_llm_output(text)
        assert "```" not in r
        assert "def f()" in r

    def test_removes_prompt_markers(self):
        text = (
            "Code actuel :\n"
            "def old(): pass\n"
            "Instructions :\n"
            "Add a docstring\n"
            "def new():\n    pass\n"
        )
        r = clean_llm_output(text)
        assert "Code actuel" not in r
        assert "Instructions" not in r

    def test_normalizes_crlf(self):
        text = "def f():\r\n    pass\r\n"
        r = clean_llm_output(text)
        assert "\r" not in r
        assert "def f():" in r

    def test_keeps_from_first_def(self):
        text = "some header\ndef f():\n    pass\n"
        r = clean_llm_output(text)
        assert r.startswith("def f()")

    def test_fallback_from_def_split(self):
        """
        Sans 'def' dans le texte, clean_llm_output retourne le texte
        tel quel (comportement original).
        """
        text = "garbage without def keyword"
        r = clean_llm_output(text)
        assert r == "garbage without def keyword"
