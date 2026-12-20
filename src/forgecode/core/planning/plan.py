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

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from forgecode.core.exceptions import ForgeCodeError

from forgecode.core.logger import LoggerManager

if TYPE_CHECKING:
    from forgecode.core.planning.plan_codec import (
        plan_from_dict,
        plan_to_dict,
    )

logger = LoggerManager.get_logger(__name__)

# Maximum number of steps in a plan. Guards against LLM runaway.
MAX_PLAN_STEPS = 10

_VALID_STEP_TYPES: frozenset[str] = frozenset({
    "analysis",
    "edit",
    "read",
    "search",
    "list",
    "ast_edit",
    "test",
    "review",
    "command",
    "execute",
    "finish",
    # Default value for ``PlanStep.type`` when not provided
    # (legacy callers, minimal test fixtures). The LLM prompt
    # always requires an explicit valid type.
    "unknown",
})

# Required args per tool. A step whose ``tool`` is listed here MUST
# provide these keys in ``args``. This is a defense-in-depth check:
# the prompt tells the LLM to fill ``args``, but small models often
# emit ``args: {}`` and rely on ``files`` alone (which is metadata,
# not a substitute).
_REQUIRED_ARGS: dict[str, frozenset[str]] = {
    "write_file": frozenset({"path", "content"}),
    "edit_file": frozenset({"path", "old", "new"}),
    "read_file": frozenset({"path"}),
    "run_command": frozenset({"command"}),
    "apply_patch": frozenset({"patch"}),
}

# Known tool names (for detecting Bug C: type = tool name).
# A ``type`` field that matches one of these is a tool name, not
# a valid step category → repaired to "edit".
_KNOWN_TOOL_NAMES: frozenset[str] = frozenset({
    "write_file",
    "edit_file",
    "read_file",
    "run_tests",
    "run_command",
    "apply_patch",
    "ast_edit",
    "extract_to_file",
    "auto_refactor",
    "generate_patch_from_instructions",
    "search_in_files",
    "list_files",
    "file_exists",
})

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
    # D34.4-01 : champs exécutables (produits par le LLM)
    type: str = "unknown"
    tool: str | None = None
    args: dict[str, Any] = field(default_factory=dict)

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

def _check_step_types(plan: Plan) -> None:
    for step in plan.steps:
        if step.type == "unknown":
            logger.warning(
                "step %d: type='unknown' (default). "
                "The LLM should provide a valid type.",
                step.id,
            )
            continue
        if step.type not in _VALID_STEP_TYPES:
            raise PlanError(
                f"step {step.id}: invalid type {step.type!r}. "
                f"Expected one of: {sorted(_VALID_STEP_TYPES)}. "
                f"NOTE: 'type' is the step category (e.g. 'edit'), "
                f"NOT the tool name (e.g. 'write_file')."
            )

def _check_tool_args(plan: Plan) -> None:
    """Raise PlanError if a step's tool is missing required args.

    The prompt instructs the LLM to fill ``args`` per tool, but
    small models frequently emit ``args: {}`` and rely on ``files``
    alone. ``files`` is metadata (which files the step touches);
    ``args`` is what the tool actually needs. This check catches
    the mistake before execution.
    """
    for step in plan.steps:
        if not step.tool:
            continue
        required = _REQUIRED_ARGS.get(step.tool)
        if not required:
            continue
        provided = set(step.args.keys()) if isinstance(step.args, dict) else set()
        missing = required - provided
        if missing:
            raise PlanError(
                f"step {step.id}: tool {step.tool!r} missing required "
                f"args: {sorted(missing)}. "
                f"Provide args = {{...}} with these keys. "
                f"NOTE: 'files' is metadata, not a substitute for 'args'."
            )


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
    _check_step_types(plan)
    _check_tool_args(plan)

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


# ----------------------------------------------------------------------
# Serialization (public, réutilisable — bloc 32+)
# ----------------------------------------------------------------------

def _repair_step_type(raw_type: str) -> str:
    """Bug C : ``type`` = nom de tool → ``"edit"``.

    Le LLM confond parfois ``type`` (catégorie d'étape) et ``tool``
    (nom d'outil). Un ``type`` qui correspond à un tool connu est
    réparé en ``"edit"`` (la catégorie correcte pour write_file,
    edit_file, apply_patch, etc.).
    """
    if raw_type in _KNOWN_TOOL_NAMES:
        logger.debug(
            "repair: step type %r is a tool name → 'edit'", raw_type
        )
        return "edit"
    return raw_type


def _repair_step_args(
    tool: str | None,
    args: dict[str, Any],
    files: tuple[str, ...],
) -> dict[str, Any]:
    """Bug D : ``args`` vide + ``files`` non vide → ``args.path``.

    Le LLM émet parfois ``args: {}`` et met le chemin dans ``files``.
    Pour ``write_file``, on peut réparer : ``args = {"path": files[0],
    "content": ""}``. Le contenu vide sera rempli par un step
    ultérieur ou le LLM (via revise).

    Pour ``edit_file``, on ne répare PAS (``old`` / ``new`` ne
    peuvent pas être devinés). La validation rejettera.
    """
    if tool != "write_file":
        return args
    if args:
        return args
    if not files:
        return args
    logger.debug(
        "repair: write_file with empty args and files=%r → "
        "args.path=files[0]", files,
    )
    return {"path": files[0], "content": ""}

# ----------------------------------------------------------------------
# Lazy re-export of plan_codec (PEP 562) — breaks the import cycle
# ----------------------------------------------------------------------
# plan_codec imports plan (models + validation + repair). If plan.py
# imported plan_codec at top-level, we'd have a cycle. Instead, we
# expose plan_from_dict / plan_to_dict via module-level __getattr__,
# which imports plan_codec on first access.

_LAZY_CODEC_EXPORTS: dict[str, str] = {
    "plan_from_dict": "forgecode.core.planning.plan_codec",
    "plan_to_dict": "forgecode.core.planning.plan_codec",
}


def __getattr__(name: str) -> Any:
    """Lazy re-export of plan_codec symbols (PEP 562).

    ``plan_codec`` imports ``plan`` at top-level (models, validation,
    repair). Importing it eagerly from ``plan`` would create a cycle.
    This module-level ``__getattr__`` resolves the codec symbols on
    first access and caches them in ``globals()``.
    """
    if name in _LAZY_CODEC_EXPORTS:
        import importlib

        mod = importlib.import_module(_LAZY_CODEC_EXPORTS[name])
        value = getattr(mod, name)
        globals()[name] = value  # cache for subsequent accesses
        return value
    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}"
    )

__all__ = [
    "MAX_PLAN_STEPS",
    "Plan",
    "PlanError",
    "PlanStep",
    "plan_from_dict",
    "plan_to_dict",
    "validate_plan",
]
