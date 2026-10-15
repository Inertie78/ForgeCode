# tests/models/test_task_detector.py

from forgecode.models.selection.task_detector import TaskDetector


def test_task_detector_analysis():
    d = TaskDetector()
    assert d.detect("Peux-tu analyser ce code ?") == "analysis"


def test_task_detector_refactor():
    d = TaskDetector()
    assert d.detect("refactor this please") == "refactor"


def test_task_detector_general():
    d = TaskDetector()
    assert d.detect("hello world") == "general"
