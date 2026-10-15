# tests/models/test_task_score.py

from forgecode.models.selection.scoring.task_score import TaskScore


def test_task_score_reasoning():
    ts = TaskScore()
    entry = {"role": "reasoning"}
    assert ts.compute(entry, "analysis") == 4
