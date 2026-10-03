# tests/unit/models/backends/ollama/test_text_cleaner.py

import pytest

from forgecode.models.backends.ollama.text_cleaner import clean_text


class TestCleanTextEmpty:
    def test_empty_string(self):
        assert clean_text("") == ""

    def test_none(self):
        assert clean_text(None) == ""

    def test_whitespace_only(self):
        assert clean_text("   \n  ") == ""


class TestCleanTextMarkdown:
    def test_strip_json_fence(self):
        raw = '```json\n{"a": 1}\n```'
        assert clean_text(raw) == '{"a": 1}'

    def test_strip_plain_fence(self):
        raw = '```\n{"a": 1}\n```'
        assert clean_text(raw) == '{"a": 1}'

    def test_no_fence(self):
        assert clean_text('{"a": 1}') == '{"a": 1}'


class TestCleanTextJsonExtraction:
    def test_whole_text_is_json(self):
        assert clean_text('{"a": 1, "b": 2}') == '{"a": 1, "b": 2}'

    def test_json_embedded_in_text(self):
        raw = 'Voici le résultat: {"goal": "x", "steps": []} fin.'
        result = clean_text(raw)
        assert result == '{"goal": "x", "steps": []}'

    def test_goal_steps_pattern(self):
        raw = 'blah {"goal": "g", "steps": [1,2]} blah'
        assert clean_text(raw) == '{"goal": "g", "steps": [1,2]}'

    def test_nested_json_object(self):
        raw = 'prefix {"a": {"b": 1}} suffix'
        result = clean_text(raw)
        assert result == '{"a": {"b": 1}}'

    def test_invalid_json_returns_cleaned_text(self):
        raw = "not json at all"
        assert clean_text(raw) == "not json at all"
