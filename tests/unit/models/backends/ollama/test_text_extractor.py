# tests/unit/models/backends/ollama/test_text_extractor.py

from dataclasses import dataclass
from typing import Optional

from forgecode.models.backends.ollama.text_extractor import extract_text_from_response


@dataclass
class FakeMessage:
    content: str


@dataclass
class FakeChatResponse:
    message: Optional[FakeMessage] = None


class TestExtractFromChatResponseObject:
    def test_simple_content(self):
        res = FakeChatResponse(message=FakeMessage(content='{"a": 1}'))
        assert extract_text_from_response(res) == '{"a": 1}'

    def test_content_with_markdown(self):
        res = FakeChatResponse(message=FakeMessage(content='```json\n{"a": 1}\n```'))
        assert extract_text_from_response(res) == '{"a": 1}'

    def test_message_none(self):
        res = FakeChatResponse(message=None)
        assert extract_text_from_response(res) == ""


class TestExtractFromDict:
    def test_dict_with_message(self):
        res = {"message": {"content": '{"a": 1}'}}
        assert extract_text_from_response(res) == '{"a": 1}'

    def test_dict_with_content(self):
        res = {"content": '{"a": 1}'}
        assert extract_text_from_response(res) == '{"a": 1}'

    def test_dict_with_response(self):
        res = {"response": '{"a": 1}'}
        assert extract_text_from_response(res) == '{"a": 1}'

    def test_dict_empty(self):
        assert extract_text_from_response({}) == ""


class TestExtractFromList:
    def test_list_of_chunks(self):
        res = [
            {"message": {"content": "part1"}},
            {"message": {"content": "part2"}},
        ]
        assert extract_text_from_response(res) == "part1part2"

    def test_list_ignores_non_dict(self):
        res = ["ignore", {"message": {"content": "x"}}]
        assert extract_text_from_response(res) == "x"

    def test_empty_list(self):
        assert extract_text_from_response([]) == ""


class TestExtractEdgeCases:
    def test_none(self):
        assert extract_text_from_response(None) == ""

    def test_string(self):
        assert extract_text_from_response("hello") == ""

    def test_unknown_object(self):
        class Foo:
            pass
        assert extract_text_from_response(Foo()) == ""

    def test_priority_chat_response_over_dict(self):
        """Si res a .message, on l'utilise en priorité."""
        class Res:
            def __init__(self):
                self.message: Optional[FakeMessage] = FakeMessage(
                    content='{"from": "attr"}'
                )
            def dict(self):
                return {"message": {"content": '{"from": "dict"}'}}
        assert extract_text_from_response(Res()) == '{"from": "attr"}'

    def test_dict_with_choices(self):
        """Format OpenAI : choices[0].message.content."""
        res = {"choices": [{"message": {"content": '{"a": 1}'}}]}
        assert extract_text_from_response(res) == '{"a": 1}'


    def test_choices_empty_list(self):
        res = {"choices": []}
        assert extract_text_from_response(res) == ""


    def test_choices_message_none(self):
        res = {"choices": [{"message": None}]}
        assert extract_text_from_response(res) == ""
