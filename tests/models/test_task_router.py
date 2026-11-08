# tests/models/test_task_router.py

from __future__ import annotations

from forgecode.models.selection.task_router import TaskRouter
from forgecode.models.selection.task_detector import TaskDetector
from forgecode.models.selection.scoring.selector import ModelSelector


class DummySelector(ModelSelector):
    def __init__(self):
        self.last = None

    def pick_best_for_task(self, task):
        self.last = task
        return f"model_for_{task}"


def test_task_router_basic():
    selector = DummySelector()
    detector = TaskDetector()
    router = TaskRouter(selector, detector)

    out = router.route("please debug this")

    assert out == "model_for_debug"
    assert selector.last == "debug"
