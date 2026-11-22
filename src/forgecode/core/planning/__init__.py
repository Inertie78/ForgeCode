# core/planning/__init__.py

"""Planning — autonomous plan generation for ForgeCode (bloc 31).

Public API:

- ``Plan`` / ``PlanStep``: structured, frozen representation of a plan.
- ``PlanError``: raised when a plan is structurally invalid.
- ``MAX_PLAN_STEPS``: hard cap on plan size.
- ``validate_plan``: structural validation of a plan.
- ``AutonomousPlanner``: transforms an objective into a ``Plan``.
"""

from forgecode.core.planning.autonomous_planner import AutonomousPlanner
from forgecode.core.planning.plan import (
    MAX_PLAN_STEPS,
    Plan,
    PlanError,
    PlanStep,
    validate_plan,
)

__all__ = [
    "AutonomousPlanner",
    "MAX_PLAN_STEPS",
    "Plan",
    "PlanError",
    "PlanStep",
    "validate_plan",
]
