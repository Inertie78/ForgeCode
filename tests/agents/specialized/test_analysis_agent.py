# tests/agents/specialized/test_analysis_agent.py

import json
from unittest.mock import MagicMock

import pytest

from forgecode.agents.specialized.analysis_agent import AnalysisAgent


@pytest.fixture
def agent():
    return AnalysisAgent(llm=MagicMock(), tools=MagicMock(), memory=MagicMock())


class TestExtractAnalysisHappyPath:
    def test_valid_json(self, agent):
        text = json.dumps({"analysis": "This is a good analysis."})
        assert agent._extract_analysis(text) == {"analysis": "This is a good analysis."}

    def test_analysis_is_not_string(self, agent):
        text = json.dumps({"analysis": 42})
        assert agent._extract_analysis(text) == {"analysis": "42"}


class TestExtractAnalysisInvalidJson:
    def test_invalid_json_no_analysis_keyword(self, agent):
        text = "not json at all"
        assert agent._extract_analysis(text) == {"analysis": ""}

    def test_invalid_json_with_analysis_regex_fallback(self, agent, monkeypatch):
        """JSON invalide (simulé) → fallback regex sur le texte brut."""
        def boom(_text):
            raise ValueError("simulated parse failure")

        monkeypatch.setattr(
            "forgecode.agents.specialized.analysis_agent.extract_json",
            boom,
        )
        text = 'blah "analysis": "recovered value" blah'
        assert agent._extract_analysis(text) == {"analysis": "recovered value"}

    def test_parsed_is_not_dict(self, agent):
        text = "[1, 2, 3]"
        assert agent._extract_analysis(text) == {"analysis": ""}


class TestExtractAnalysisPlanRejection:
    def test_plan_with_analysis_field(self, agent):
        text = json.dumps({"goal": "x", "analysis": "kept"})
        assert agent._extract_analysis(text) == {"analysis": "kept"}

    def test_plan_with_long_string_fallback(self, agent):
        text = json.dumps({"goal": "x", "description": "a long enough string here"})
        assert agent._extract_analysis(text) == {
            "analysis": "Extracted from description: a long enough string here"
        }

    def test_plan_with_no_usable_field(self, agent):
        text = json.dumps({"goal": "x", "count": 5})
        assert agent._extract_analysis(text) == {"analysis": ""}


class TestExtractAnalysisMissingField:
    def test_missing_analysis_with_long_string(self, agent):
        text = json.dumps({"other": "a sufficiently long string"})
        assert agent._extract_analysis(text) == {
            "analysis": "a sufficiently long string"
        }

    def test_missing_analysis_with_short_string(self, agent):
        text = json.dumps({"other": "short"})
        assert agent._extract_analysis(text) == {"analysis": ""}


class TestEmptyAnalysis:
    def test_returns_empty_dict(self, agent):
        assert agent._empty_analysis() == {"analysis": ""}
