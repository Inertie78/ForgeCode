# models/selection/task_router.py

from __future__ import annotations
from .scoring.selector import ModelSelector
from .task_detector import TaskDetector


class TaskRouter:
    """
    TaskRouter v4
    - Détection via TaskDetector
    - Sélection via ModelSelector
    """

    def __init__(self, selector: ModelSelector, detector: TaskDetector | None = None):
        self.selector = selector
        self.detector = detector or TaskDetector()

    def route(self, text: str) -> str:
        task = self.detector.detect(text)
        return self.selector.pick_best_for_task(task)
