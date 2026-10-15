# tests/agents/test_react_parser.py

import pytest
from forgecode.agents.react.parser import ReactParser


def test_parse_basic():
    text = """Thought: I think
Action: search
ActionInput: {"query": "hello"}"""

    p = ReactParser()
    thought, action, action_input = p.parse(text)

    assert thought == "I think"
    assert action == "search"
    assert action_input == {"query": "hello"}


def test_parse_missing_fields():
    text = "Just a message"

    p = ReactParser()
    thought, action, action_input = p.parse(text)

    assert thought == "Just a message"
    assert action == "finish"
    assert action_input == {}


def test_parse_multiline_thought():
    text = """Thought: First line
Second line
Action: run"""

    p = ReactParser()
    thought, action, _ = p.parse(text)

    assert thought == "First line\nSecond line"
    assert action == "run"
