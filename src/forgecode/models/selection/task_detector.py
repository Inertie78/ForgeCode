# models/selection/task_detector.py

from __future__ import annotations
from .task_rules import TASK_KEYWORDS


class TaskDetector:
    """
    Détection de tâche basée sur des règles extensibles.
    """

    def detect(self, text: str) -> str:
        t = text.lower()

        for task, keywords in TASK_KEYWORDS.items():
            if any(k in t for k in keywords):
                return task

        return "general"
