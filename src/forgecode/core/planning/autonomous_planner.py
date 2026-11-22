# core/planning/autonomous_planner.py

"""AutonomousPlanner — transform a high-level objective into a Plan.

The planner is deliberately thin: it

1. builds a project summary via the indexer,
2. renders a single prompt from ``prompts/planning/AUTONOMOUS_PLAN.md``,
3. asks the LLM for one JSON object,
4. parses the JSON defensively,
5. validates the plan,
6. enriches steps with known files (defensive targeting).

It does **not** execute anything, touch the filesystem, or call
tools. That is the orchestrator's job (bloc 31 chantier 2 and
beyond).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from forgecode.core.exceptions import LLMError
from forgecode.core.indexer import (
    ProjectSummary,
    build_project_summary_async,
    render_markdown,
)
from forgecode.core.logger import LoggerManager
from forgecode.core.planning.plan import (
    MAX_PLAN_STEPS,
    Plan,
    PlanError,
    PlanStep,
    validate_plan,
)
from forgecode.models.core.base import BaseLLM
from forgecode.prompts import get_prompt_path
from forgecode.utils.prompts.manager import PromptManager


logger = LoggerManager.get_logger(__name__)


# Prompt template file name inside ``prompts/planning/``.
_PROMPT_FILE = "AUTONOMOUS_PLAN.md"

# JSON schema shown to the LLM in the prompt. Kept as a module
# constant so the prompt file and the parser share one source of
# truth for field names.
_PLAN_SCHEMA = """\
{
  "objective": "<verbatim copy of the OBJECTIVE>",
  "rationale": "<one paragraph explaining the decomposition>",
  "is_complete": true | false,
  "steps": [
    {
      "id": <unique integer>,
      "description": "<one imperative sentence>",
      "files": ["<workspace-relative path>", ...],
      "symbols": ["<function or class name>", ...],
      "depends_on": [<step id>, ...],
      "success_criteria": "<how a human would verify success>"
    }
  ]
}
"""


class AutonomousPlanner:
    """Produce a :class:`Plan` from an objective using an LLM.

    The planner is stateless beyond its two collaborators. A new
    instance can be reused for many objectives; nothing is mutated
    between calls.

    Args:
        llm: The language model. Any :class:`BaseLLM` subclass
            works (``LazyLLM``, ``OllamaLLM``, ``LlamaCppLLM``,
            test doubles).
    """

    def __init__(self, llm: BaseLLM) -> None:
        self._llm = llm
        # ``PromptManager.load()`` honors ``base_path``, unlike
        # ``PromptManager.render()`` whose default ``TemplateEngine``
        # uses cwd-relative paths. See ``_build_prompt``.
        self._prompt_manager = PromptManager(
            base_path=str(get_prompt_path("planning"))
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def plan(self, objective: str, workspace: Path) -> Plan:
        """Build a plan for ``objective`` in ``workspace``.

        Args:
            objective: The user's high-level goal, verbatim.
            workspace: Absolute path to the project root.

        Returns:
            A validated :class:`Plan`.

        Raises:
            PlanError: If the plan is structurally invalid
                (empty objective, >10 steps, duplicate ids,
                unknown ``depends_on``, cycle) or if the planner
                is asked to produce a plan for an empty objective.
            LLMError: If the LLM response is empty, is not valid
                JSON, or if the prompt template is missing.
        """
        if not objective or not objective.strip():
            raise PlanError("objective must be a non-empty string")

        summary = await build_project_summary_async(str(workspace))
        prompt = self._build_prompt(objective, summary)

        request = self._llm.build_request(
            system_prompt="",
            messages=[{"role": "user", "content": prompt}],
        )
        response = await self._llm.complete(request)

        if not response.text or not response.text.strip():
            raise LLMError("LLM returned an empty response")

        plan = self._parse_llm_response(response.text)
        plan = self._target_files(plan, summary)
        validate_plan(plan)

        logger.debug(
            "AutonomousPlanner: %d step(s), is_complete=%s, "
            "objective=%r",
            len(plan.steps),
            plan.is_complete,
            objective[:60],
        )
        return plan

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    def _build_prompt(
        self, objective: str, summary: ProjectSummary
    ) -> str:
        """Build the planning prompt for ``objective``.

        The template is loaded via ``PromptManager.load()`` rather
        than ``PromptManager.render()``: the latter delegates to a
        ``TemplateEngine`` whose default ``base_paths`` are
        cwd-relative (``prompts/react``, ``prompts/autonomous``,
        …) and ignore the manager's ``base_path``. ``load()`` honors
        ``base_path`` correctly, so we substitute ``{{VAR}}``
        placeholders ourselves — exactly what ``TemplateEngine``
        does internally, but with the right root.

        Raises:
            LLMError: if the prompt template is missing. This is a
                deployment bug, not an LLM failure, but LLMError
                keeps the failure at the same boundary.
        """
        try:
            template = self._prompt_manager.load(
                _PROMPT_FILE, required=True
            )
        except FileNotFoundError as exc:
            raise LLMError(
                f"Planning prompt '{_PROMPT_FILE}' is missing: {exc}"
            ) from exc

        replacements = {
            "OBJECTIVE": objective,
            "PROJECT_SUMMARY": render_markdown(summary),
            "MAX_STEPS": str(MAX_PLAN_STEPS),
            "SCHEMA": _PLAN_SCHEMA,
        }
        for key, value in replacements.items():
            template = template.replace(f"{{{{{key}}}}}", value)
        return template

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def _parse_llm_response(self, raw: str) -> Plan:
        """Parse a raw LLM response into a :class:`Plan`.

        Raises:
            LLMError: if ``raw`` is not valid JSON.
            PlanError: if the parsed JSON is not a JSON object, or
                if it has the right shape but violates plan
                invariants (missing required fields, invalid types).
        """
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMError(
                f"LLM response is not valid JSON: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise PlanError(
                f"LLM response must be a JSON object, got "
                f"{type(data).__name__}"
            )

        plan = self._plan_from_dict(data)
        validate_plan(plan)
        return plan

    @staticmethod
    def _plan_from_dict(data: dict[str, Any]) -> Plan:
        """Build a :class:`Plan` from a dict, validating field types.

        Unknown keys at plan and step level are silently dropped:
        the LLM must not be able to smuggle extra state into the
        plan object.
        """
        objective = data.get("objective")
        if not isinstance(objective, str):
            raise PlanError(
                "plan.objective must be a string, "
                f"got {type(objective).__name__}"
            )

        is_complete = data.get("is_complete")
        if not isinstance(is_complete, bool):
            raise PlanError(
                "plan.is_complete must be a boolean, "
                f"got {type(is_complete).__name__}"
            )

        rationale = data.get("rationale", "")
        if not isinstance(rationale, str):
            raise PlanError(
                "plan.rationale must be a string, "
                f"got {type(rationale).__name__}"
            )

        raw_steps = data.get("steps")
        if not isinstance(raw_steps, list):
            raise PlanError(
                "plan.steps must be a list, "
                f"got {type(raw_steps).__name__}"
            )

        steps = tuple(
            AutonomousPlanner._step_from_dict(item, idx)
            for idx, item in enumerate(raw_steps)
        )
        return Plan(
            objective=objective,
            steps=steps,
            is_complete=is_complete,
            rationale=rationale,
        )

    @staticmethod
    def _step_from_dict(item: Any, idx: int) -> PlanStep:
        """Build a :class:`PlanStep` from a dict, validating types."""
        if not isinstance(item, dict):
            raise PlanError(
                f"plan.steps[{idx}] must be an object, "
                f"got {type(item).__name__}"
            )

        raw_id = item.get("id")
        if not isinstance(raw_id, int) or isinstance(raw_id, bool):
            raise PlanError(
                f"plan.steps[{idx}].id must be an integer, "
                f"got {type(raw_id).__name__}"
            )

        description = item.get("description")
        if not isinstance(description, str):
            raise PlanError(
                f"plan.steps[{idx}].description must be a string, "
                f"got {type(description).__name__}"
            )

        return PlanStep(
            id=raw_id,
            description=description,
            files=AutonomousPlanner._coerce_str_tuple(
                item.get("files", ()), f"plan.steps[{idx}].files"
            ),
            symbols=AutonomousPlanner._coerce_str_tuple(
                item.get("symbols", ()), f"plan.steps[{idx}].symbols"
            ),
            depends_on=AutonomousPlanner._coerce_int_tuple(
                item.get("depends_on", ()), f"plan.steps[{idx}].depends_on"
            ),
            success_criteria=AutonomousPlanner._coerce_str(
                item.get("success_criteria", ""),
                f"plan.steps[{idx}].success_criteria",
            ),
        )

    # ------------------------------------------------------------------
    # Type coercers (private)
    # ------------------------------------------------------------------

    @staticmethod
    def _coerce_str(value: Any, where: str) -> str:
        if not isinstance(value, str):
            raise PlanError(
                f"{where} must be a string, got {type(value).__name__}"
            )
        return value

    @staticmethod
    def _coerce_str_tuple(value: Any, where: str) -> tuple[str, ...]:
        if not isinstance(value, (list, tuple)):
            raise PlanError(
                f"{where} must be a list, got {type(value).__name__}"
            )
        for i, item in enumerate(value):
            if not isinstance(item, str):
                raise PlanError(
                    f"{where}[{i}] must be a string, "
                    f"got {type(item).__name__}"
                )
        return tuple(value)

    @staticmethod
    def _coerce_int_tuple(value: Any, where: str) -> tuple[int, ...]:
        if not isinstance(value, (list, tuple)):
            raise PlanError(
                f"{where} must be a list, got {type(value).__name__}"
            )
        for i, item in enumerate(value):
            if not isinstance(item, int) or isinstance(item, bool):
                raise PlanError(
                    f"{where}[{i}] must be an integer, "
                    f"got {type(item).__name__}"
                )
        return tuple(value)

    # ------------------------------------------------------------------
    # File targeting (defensive)
    # ------------------------------------------------------------------

    @staticmethod
    def _target_files(plan: Plan, summary: ProjectSummary) -> Plan:
        """Filter step ``files`` against the project's known files.

        The planner does **not** do semantic matching (symbol →
        file). ``ProjectSummary`` does not expose per-file symbols,
        so any symbol-to-file mapping would be guesswork. Instead
        we do a defensive filter: drop files the LLM proposed that
        are not present in the internal dependency graph. This
        catches hallucinations without inventing a targeting
        algorithm.

        If **every** step ends up with an empty ``files`` list and
        the plan claims ``is_complete=True``, the plan is downgraded
        to ``is_complete=False`` — the LLM hallucinated all paths
        and we refuse to execute.

        Args:
            plan: The plan produced by the LLM.
            summary: The project summary used for the prompt.

        Returns:
            A new :class:`Plan` with filtered ``files`` and, if
            needed, ``is_complete`` downgraded.
        """
        known_files = _known_files_from_summary(summary)
        if not known_files:
            # No graph at all (e.g. empty workspace). Do not
            # downgrade — the LLM had nothing to anchor to and
            # we cannot validate anything either way.
            return plan

        filtered_steps: list[PlanStep] = []
        empty_after_filter = 0
        for step in plan.steps:
            kept = tuple(f for f in step.files if f in known_files)
            if step.files and not kept:
                empty_after_filter += 1
            filtered_steps.append(
                PlanStep(
                    id=step.id,
                    description=step.description,
                    files=kept,
                    symbols=step.symbols,
                    depends_on=step.depends_on,
                    success_criteria=step.success_criteria,
                )
            )

        downgrade = (
            plan.is_complete
            and empty_after_filter == len(plan.steps)
            and len(plan.steps) > 0
        )
        if not downgrade:
            return Plan(
                objective=plan.objective,
                steps=tuple(filtered_steps),
                is_complete=plan.is_complete,
                rationale=plan.rationale,
            )

        logger.warning(
            "AutonomousPlanner: all %d step(s) referenced unknown "
            "files; downgrading is_complete to False",
            len(plan.steps),
        )
        return Plan(
            objective=plan.objective,
            steps=tuple(filtered_steps),
            is_complete=False,
            rationale=(
                plan.rationale
                + " (all proposed files are unknown to the indexer; "
                "plan downgraded to incomplete)"
            ),
        )


def _known_files_from_summary(summary: ProjectSummary) -> set[str]:
    """Return every path that appears in the internal dep graph.

    Uses both ``nodes`` and ``edges``: ``nodes`` is the exhaustive
    set of indexed files, ``edges`` is the subset that happens to
    have an internal dependency. A project whose modules are only
    connected by relative imports (or not connected at all) still
    has ``nodes`` populated even when ``edges`` is empty.
    """
    graph = summary.dependencies_internal
    known: set[str] = set(graph.nodes)
    for src, dst in graph.edges:
        known.add(src)
        known.add(dst)
    return known

__all__ = ["AutonomousPlanner"]
