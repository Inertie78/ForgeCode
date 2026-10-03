# models/selection/scoring/selector.py

from __future__ import annotations
from typing import Optional

from ...core.hardware import detect_hardware
from .base_score import BaseScore
from .task_score import TaskScore


class ModelSelector:
    """
    ModelSelector v4
    - Score statique (BaseScore)
    - Score dynamique (TaskScore)
    - Sélection simple
    """

    def __init__(self, mm):
        self.mm = mm
        self.hw = detect_hardware()
        self.base = BaseScore(self.hw)
        self.task = TaskScore()

    def get_by_role(self, role: str) -> list[str]:
        return [
            name for name, entry in self.mm._registry.items()
            if entry.get("role") == role
        ]

    def total_score(self, name: str, task: Optional[str]) -> float:
        entry = self.mm._registry[name]
        score = self.base.compute(entry)
        if task:
            score += self.task.compute(entry, task)
        return score

    def pick_best_for_task(self, task: str) -> str:
        candidates = [
            name for name, entry in self.mm._registry.items()
            if entry.get("role") != "disabled"
        ]
        scored = [(name, self.total_score(name, task)) for name in candidates]
        scored.sort(key=lambda x: -x[1])
        return scored[0][0]

    def pick_best(self) -> str:
        candidates = [
            name for name, entry in self.mm._registry.items()
            if entry.get("role") != "disabled"
        ]
        scored = [(name, self.total_score(name, None)) for name in candidates]
        scored.sort(key=lambda x: -x[1])
        return scored[0][0]
