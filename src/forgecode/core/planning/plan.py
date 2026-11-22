# core/planning/plan.py

"""Plan and PlanStep — structured representation of an autonomous plan.

A :class:`Plan` is produced by :class:`AutonomousPlanner` from a
high-level objective. It is a tuple of :class:`PlanStep` objects,
each declaring the files and symbols it touches, its dependencies,
and a success criterion.

The dataclasses are frozen: ``Plan`` and ``PlanStep`` are immutable
value objects. Tuples (not lists) are used so that ``frozen=True``
actually means "immutable" — a frozen dataclass holding a list is
still mutable through that list.
"""

from __future__ import annotations

from dataclasses import dataclass

from forgecode.core.exceptions import ForgeCodeError


# Maximum number of steps in a plan. Guards against LLM runaway.
MAX_PLAN_STEPS = 10


class PlanError(ForgeCodeError):
    """Raised when a :class:`Plan` is structurally invalid."""


@dataclass(frozen=True)
class PlanStep:
    """A single atomic step in a plan.

    Attributes:
        id: Unique identifier within the plan (not required to be
            contiguous — an LLM may number steps ``1..n``).
        description: Human-readable description of what to do.
        files: Workspace-relative paths the step touches.
        symbols: Function or class names the step touches.
        depends_on: Ids of steps that must complete first.
        success_criteria: How to verify the step succeeded.
    """

    id: int
    description: str
    files: tuple[str, ...] = ()
    symbols: tuple[str, ...] = ()
    depends_on: tuple[int, ...] = ()
    success_criteria: str = ""


@dataclass(frozen=True)
class Plan:
    """A structured plan for an objective.

    Attributes:
        objective: The user's high-level goal, verbatim.
        steps: Ordered tuple of :class:`PlanStep`.
        is_complete: ``False`` when the planner is uncertain (e.g.
            missing targets, ambiguous request). Callers must not
            execute incomplete plans without human escalation.
        rationale: Why this plan was chosen (free-form).
    """

    objective: str
    steps: tuple[PlanStep, ...]
    is_complete: bool
    rationale: str = ""


def validate_plan(plan: Plan) -> None:
    """Validate the structural integrity of a plan.

    Checks performed (in order):

    1. ``objective`` is non-empty.
    2. At least one step, at most :data:`MAX_PLAN_STEPS`.
    3. Step ids are unique.
    4. Every ``depends_on`` id refers to an existing step.
    5. No step depends on itself.
    6. No cycle in the ``depends_on`` graph.

    Args:
        plan: The plan to validate.

    Raises:
        PlanError: If any check fails. Message names the exact issue.
    """
    _check_objective(plan)
    _check_step_count(plan)
    _check_unique_ids(plan)
    _check_dependencies(plan)
    _check_no_cycle(plan)


# ----------------------------------------------------------------------
# Individual checks
# ----------------------------------------------------------------------


def _check_objective(plan: Plan) -> None:
    """Raise PlanError if ``plan.objective`` is empty."""
    if not plan.objective or not plan.objective.strip():
        raise PlanError("plan.objective must be a non-empty string")


def _check_step_count(plan: Plan) -> None:
    """Raise PlanError if ``len(plan.steps)`` is 0 or too large."""
    n_steps = len(plan.steps)
    if n_steps == 0:
        raise PlanError("plan must contain at least one step")
    if n_steps > MAX_PLAN_STEPS:
        raise PlanError(
            f"plan has {n_steps} steps, max is {MAX_PLAN_STEPS}"
        )


def _check_unique_ids(plan: Plan) -> None:
    """Raise PlanError if two steps share the same id."""
    ids = [step.id for step in plan.steps]
    if len(ids) != len(set(ids)):
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        raise PlanError(f"plan has duplicate step ids: {duplicates}")


def _check_dependencies(plan: Plan) -> None:
    """Raise PlanError on unknown ``depends_on`` ids or self-loops."""
    known_ids = {step.id for step in plan.steps}
    for step in plan.steps:
        _check_step_dependencies(step, known_ids)


def _check_step_dependencies(
    step: PlanStep, known_ids: set[int]
) -> None:
    """Raise PlanError if ``step.depends_on`` is invalid."""
    for dep in step.depends_on:
        if dep not in known_ids:
            raise PlanError(
                f"step {step.id} depends on unknown step id {dep}"
            )
    if step.id in step.depends_on:
        raise PlanError(f"step {step.id} depends on itself")


def _check_no_cycle(plan: Plan) -> None:
    """Raise PlanError if ``depends_on`` contains a cycle.

    Iterative DFS with three colours: white (unvisited), grey
    (on stack), black (done). A back edge to a grey node is a cycle.
    """
    by_id = {step.id: step for step in plan.steps}
    white, grey, black = 0, 1, 2
    colour: dict[int, int] = {step.id: white for step in plan.steps}

    for start in plan.steps:
        if colour[start.id] != white:
            continue
        _dfs_from(start.id, by_id, colour, white, grey, black)


def _dfs_from(
    start_id: int,
    by_id: dict[int, PlanStep],
    colour: dict[int, int],
    white: int,
    grey: int,
    black: int,
) -> None:
    """Iterative DFS from ``start_id``; raise on back edge."""
    stack: list[tuple[int, int]] = [(start_id, 0)]
    colour[start_id] = grey
    while stack:
        node_id, idx = stack[-1]
        deps = by_id[node_id].depends_on
        if idx < len(deps):
            stack[-1] = (node_id, idx + 1)
            nxt = deps[idx]
            if colour[nxt] == grey:
                raise PlanError(
                    f"cycle detected in plan (step {nxt} "
                    f"reachable from step {node_id})"
                )
            if colour[nxt] == white:
                colour[nxt] = grey
                stack.append((nxt, 0))
        else:
            colour[node_id] = black
            stack.pop()


__all__ = [
    "MAX_PLAN_STEPS",
    "Plan",
    "PlanError",
    "PlanStep",
    "validate_plan",
]
