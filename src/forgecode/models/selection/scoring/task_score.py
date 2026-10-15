# models/selection/scoring/task_score.py

class TaskScore:
    TASK_WEIGHTS = {
        "analysis": {"reasoning": 4, "reasoning_light": 3, "general": 1},
        "refactor": {"coding": 3, "reasoning": 2, "general": 1},
        "debug": {"coding": 3, "reasoning": 2},
        "generation": {"general": 2, "coding": 2},
        "reasoning": {"reasoning": 5, "reasoning_light": 3, "general": 1},
        "general": {"general": 2, "reasoning": 1},
    }

    def compute(self, entry: dict, task: str) -> float:
        role = entry.get("role", "general")
        weights = self.TASK_WEIGHTS.get(task, {})
        return weights.get(role, 0)
