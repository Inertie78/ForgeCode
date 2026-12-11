# core/planning/__init__.py

"""Planning — autonomous plan generation for ForgeCode (bloc 31).

Public API:

- ``Plan`` / ``PlanStep``: structured, frozen representation of a plan.
- ``PlanError``: raised when a plan is structurally invalid.
- ``MAX_PLAN_STEPS``: hard cap on plan size.
- ``validate_plan``: structural validation of a plan.

Note D34.3 : ``AutonomousPlanner`` n'est **pas** ré-exporté ici pour
éviter un import circulaire (``autonomous_planner`` → ``plan_record``
→ ``planning.plan`` → ``planning/__init__``). Importer directement
depuis ``forgecode.core.planning.autonomous_planner``.
"""

from forgecode.core.planning.plan import (
    MAX_PLAN_STEPS,
    Plan,
    PlanError,
    PlanStep,
    validate_plan,
)

__all__ = [
    "MAX_PLAN_STEPS",
    "Plan",
    "PlanError",
    "PlanStep",
    "validate_plan",
]
