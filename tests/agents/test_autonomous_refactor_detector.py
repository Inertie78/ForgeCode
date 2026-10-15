# tests/agents/test_autonomous_refactor_detector.py

from forgecode.agents.autonomous.refactor_detector import RefactorDetector


def test_refactor_detector():
    d = RefactorDetector()
    assert d.detect("please refactor this")
    assert not d.detect("hello world")
