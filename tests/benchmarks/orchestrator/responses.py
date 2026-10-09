# tests/benchmarks/orchestrator/responses.py

"""Réponses par défaut pour l'orchestrateur factice."""

from __future__ import annotations


PLANNER_PLAN_WRITE_FILE = """
{
  "steps": [
    {
      "type": "edit",
      "tool": "write_file",
      "path": "solution.py",
      "content": "def hello():\\n    return 'world'\\n"
    },
    {
      "type": "finish",
      "tool": "finish"
    }
  ]
}
""".strip()


PLANNER_PLAN_REVIEW_REJECT = """
{
  "steps": [
    {
      "type": "edit",
      "tool": "write_file",
      "path": "bad.py",
      "content": "def broken(\\n"
    },
    {
      "type": "finish",
      "tool": "finish"
    }
  ]
}
""".strip()


REVIEWER_APPROVE = '{"verdict": "approve", "reason": "clean"}'


REVIEWER_REJECT = '{"verdict": "reject", "reason": "incomplete"}'


CODING_SIMPLE = "def hello():\n    return 'world'\n"


FINISH_DONE = "done"


DEFAULT_RESPONSES: dict[str, str] = {
    "planner": PLANNER_PLAN_WRITE_FILE,
    "coding": CODING_SIMPLE,
    "debugger": CODING_SIMPLE,
    "reviewer": REVIEWER_APPROVE,
}
