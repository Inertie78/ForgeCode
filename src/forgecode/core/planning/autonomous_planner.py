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
    plan_from_dict,
    plan_to_dict,
    validate_plan,
)
from forgecode.models.core.base import BaseLLM
from forgecode.prompts import get_prompt_path
from forgecode.utils.prompts.manager import PromptManager

from forgecode.memory.plan_record import PlanRecord
from forgecode.memory.procedural import ProceduralMemory


logger = LoggerManager.get_logger(__name__)


# Prompt template file name inside ``prompts/planning/``.
_PROMPT_NAME = "AUTONOMOUS_PLAN"
_PROMPT_NAME_REVISE = "AUTONOMOUS_REVISE"

# Hard budget for revisions.
_MAX_REVISIONS = 3

# Failure messages are truncated before injection into the prompt.
_MAX_FAILURE_CHARS = 2000

# Tools that CREATE a new file. Their ``files`` must NEVER be
# filtered by ``_target_files``: a write_file on an unknown path
# is the legitimate creation of a new file. Filtering it would
# downgrade every plan whose purpose is to create files (bug #3,
# initial_plan_incomplete).
_CREATION_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "extract_to_file",
})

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
      "type": "analysis | edit | read | search | list | ast_edit | test | review | command | execute | finish",
      "tool": "<nom exact du tool : write_file, edit_file, read_file, run_tests, apply_patch, etc.>",
      "description": "<one imperative sentence>",
      "files": ["<workspace-relative path>", ...],
      "symbols": ["<function or class name>", ...],
      "depends_on": [<step id>, ...],
      "success_criteria": "<how a human would verify success>",
      "<tool_arg_1>": "<value>",
      "<tool_arg_2>": "<value>",
      ...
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

    def __init__(
        self,
        llm: BaseLLM,
        *,
        memory: ProceduralMemory | None = None,
        recall_k: int = 3,
        allow_unknown_files: bool = False,  # D34.3-08
    ) -> None:
        """Initialise le planner.

        Args:
            llm: Le LLM utilisé pour produire les plans.
            memory: Mémoire procédurale optionnelle (D34.2-03). Si
                ``None``, le planner se comporte comme en 34.1 (pas
                de section ``SIMILAR PLANS`` dans le prompt).
            recall_k: Nombre de plans similaires à injecter (D34.2-03).
                ``0`` désactive le recall sans changer la signature.

        Raises:
            ValueError: si ``recall_k < 0``.
        """
        if recall_k < 0:
            raise ValueError(f"recall_k must be >= 0, got {recall_k!r}")
        self._llm = llm
        # ``PromptManager`` honors ``base_path`` for both ``load()``
        # and ``render()`` (fix 0457c5b in bloc 31). See
        # ``_build_prompt``.
        self._prompt_manager = PromptManager(
            base_path=str(get_prompt_path("planning"))
        )

        self._memory = memory
        self._recall_k = recall_k
        self._allow_unknown_files = allow_unknown_files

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
        prompt = await self._build_prompt(objective, summary)

        request = self._llm.build_request(
            system_prompt="",
            messages=[{"role": "user", "content": prompt}],
        )
        response = await self._llm.complete(request)

        if not response.text or not response.text.strip():
            raise LLMError("LLM returned an empty response")

        plan = self._parse_llm_response(response.text)
        # D34.4-01 : _target_files filtre les fichiers inconnus de
        # l'indexeur, sauf si allow_unknown_files=True (objectifs
        # hors workspace, ex: /tmp/hello.txt).
        if not self._allow_unknown_files:
            plan = self._target_files(plan, summary)
        else:
            logger.info(
                "AutonomousPlanner: _target_files skipped "
                "(allow_unknown_files=True)"
            )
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
    # Revision
    # ------------------------------------------------------------------

    async def revise(
        self,
        plan: Plan,
        failure: str,
        revision_number: int = 1,
    ) -> Plan:
        """Revise ``plan`` after ``failure``.

        The planner is stateless: the caller owns the revision
        counter and passes it explicitly. This keeps
        :class:`AutonomousPlanner` decoupled from the orchestrator's
        ``AutonomousState`` and makes the budget guard testable
        without an LLM mock.

        Args:
            plan: The plan that failed.
            failure: A human-readable failure message (e.g. the
                review verdict, the executor error). Truncated to
                :data:`_MAX_FAILURE_CHARS` before being injected
                into the prompt.
            revision_number: 1-based index of this revision. When
                it exceeds :data:`_MAX_REVISIONS`, the planner
                returns the plan marked ``is_complete=False``
                **without calling the LLM** — a defense-in-depth
                guard against runaway loops.

        Returns:
            A new validated :class:`Plan`. ``is_complete`` is
            ``False`` when:

            * ``revision_number > _MAX_REVISIONS`` (budget
              exceeded — no LLM call), or
            * the LLM itself returns a plan with
              ``is_complete=False`` (the planner gave up).

        Raises:
            LLMError: if the LLM response is empty, is not valid
                JSON, or if the revision prompt template is
                missing.
            PlanError: if the LLM's JSON is structurally invalid.

        Note:
            D34.2-01 : ``SIMILAR_PLANS`` n'est injecté que dans
            :meth:`plan` (création initiale). La révision opère
            sur un plan + échec concrets, sans recall.

        """
        if revision_number > _MAX_REVISIONS:
            logger.warning(
                "AutonomousPlanner.revise: revision_number=%d "
                "exceeds max=%d; returning incomplete plan "
                "without LLM call",
                revision_number,
                _MAX_REVISIONS,
            )
            return Plan(
                objective=plan.objective,
                steps=plan.steps,
                is_complete=False,
                rationale=(
                    f"max revisions ({_MAX_REVISIONS}) exceeded; "
                    f"escalating to human. Last failure: "
                    f"{failure[:200]}"
                ),
            )

        prompt = self._build_revision_prompt(
            plan, failure, revision_number
        )

        request = self._llm.build_request(
            system_prompt="",
            messages=[{"role": "user", "content": prompt}],
        )
        response = await self._llm.complete(request)

        if not response.text or not response.text.strip():
            raise LLMError("LLM returned an empty response")

        revised = self._parse_llm_response(response.text)
        validate_plan(revised)

        logger.debug(
            "AutonomousPlanner.revise: revision #%d, %d step(s), "
            "is_complete=%s",
            revision_number,
            len(revised.steps),
            revised.is_complete,
        )
        return revised

    def _render_similar_plans(self, records: list[PlanRecord]) -> str:
        """Rend le bloc ``SIMILAR PLANS`` — D34.2-01.

        Bloc tout-ou-rien : si ``records`` est vide, retourne ``""``
        (l'en-tête ``**SIMILAR PLANS**`` disparaît aussi du prompt).
        """
        if not records:
            return ""
        lines: list[str] = [
            "**SIMILAR PLANS** (from past successful executions — "
            "use as hints, not as truth)"
        ]
        for record in records:
            steps = "; ".join(
                f"{i + 1}) {step.description}"
                for i, step in enumerate(record.plan.steps)
            )
            lines.append(
                f'- Objective: "{record.objective}" '
                f"(outcome: {record.outcome}) — Steps: {steps}"
            )
        return "\n".join(lines)

    async def _build_similar_plans_block(self, objective: str) -> str:
        """Construit le bloc ``SIMILAR PLANS`` via ``recall`` — D34.2-04.

        Dégradation silencieuse : toute exception de ``recall`` est
        logguée en warning et le bloc devient vide.
        """
        if self._memory is None or self._recall_k == 0:
            return ""
        try:
            records = await self._memory.recall(objective, k=self._recall_k)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "procedural recall failed, continuing without similar plans: %s",
                exc,
            )
            return ""
        return self._render_similar_plans(records)

    def _build_revision_prompt(
        self,
        plan: Plan,
        failure: str,
        revision_number: int,
    ) -> str:
        """Render the revision prompt.

        Raises:
            LLMError: if the prompt template is missing.
        """
        plan_json = json.dumps(
            plan_to_dict(plan), indent=2, ensure_ascii=False
        )
        truncated_failure = failure[:_MAX_FAILURE_CHARS]
        rendered = self._prompt_manager.render(
            _PROMPT_NAME_REVISE,
            PLAN=plan_json,
            FAILURE=truncated_failure,
            REVISION_NUMBER=str(revision_number),
            MAX_REVISIONS=str(_MAX_REVISIONS),
            MAX_STEPS=str(MAX_PLAN_STEPS),
            SCHEMA=_PLAN_SCHEMA,
        )
        if rendered.startswith("[TEMPLATE NOT FOUND:"):
            raise LLMError(
                f"Revision prompt '{_PROMPT_NAME_REVISE}' is "
                f"missing: {rendered}"
            )
        return rendered

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    async def _build_prompt(
        self, objective: str, summary: ProjectSummary
    ) -> str:
        """Render the planning prompt for ``objective``.

        Raises:
            LLMError: if the prompt template is missing. This is a
                deployment bug, not an LLM failure, but LLMError
                keeps the failure at the same boundary.
        """
        similar_plans_block = await self._build_similar_plans_block(objective)

        rendered = self._prompt_manager.render(
            _PROMPT_NAME,
            OBJECTIVE=objective,
            PROJECT_SUMMARY=render_markdown(summary),
            MAX_STEPS=str(MAX_PLAN_STEPS),
            SCHEMA=_PLAN_SCHEMA,
            SIMILAR_PLANS_BLOCK=similar_plans_block,
        )
        if rendered.startswith("[TEMPLATE NOT FOUND:"):
            raise LLMError(
                f"Planning prompt '{_PROMPT_NAME}' is missing: {rendered}"
            )

        return rendered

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
        import pathlib
        pathlib.Path("/tmp/forgecode_llm_raw.txt").write_text(raw, encoding="utf-8")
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

        return plan_from_dict(data)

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

        D34.4-01 : préserve ``type``, ``tool``, ``args`` lors de la
        reconstruction des ``PlanStep`` (contrat planner → executor).

        Bug #3 (initial_plan_incomplete) : les steps dont le ``tool``
        est dans ``_CREATION_TOOLS`` (write_file, extract_to_file) ne
        sont PAS filtrés. Un write_file sur un fichier inconnu est
        une création légitime, pas une erreur de ciblage. Sans ça,
        tout plan dont l'objectif est de créer des fichiers était
        downgradé à is_complete=False et escaladé en
        initial_plan_incomplete.
        """
        known_files = _known_files_from_summary(summary)
        if not known_files:
            return plan

        filtered_steps: list[PlanStep] = []
        empty_after_filter = 0
        creation_steps = 0
        for step in plan.steps:
            # Bug #3 : ne pas filtrer les steps de création.
            if step.tool in _CREATION_TOOLS:
                kept = step.files
                creation_steps += 1
            else:
                kept = tuple(f for f in step.files if f in known_files)
            if step.files and not kept and step.tool not in _CREATION_TOOLS:
                empty_after_filter += 1
            filtered_steps.append(
                PlanStep(
                    id=step.id,
                    type=step.type,
                    tool=step.tool,
                    args=step.args,
                    description=step.description,
                    files=kept,
                    symbols=step.symbols,
                    depends_on=step.depends_on,
                    success_criteria=step.success_criteria,
                )
            )

        # Bug #3 : le downgrade ne s'applique QUE si aucun step de
        # création n'est présent. Un write_file légitime ne doit
        # jamais déclencher is_complete=False.
        downgrade = (
            plan.is_complete
            and empty_after_filter == len(plan.steps)
            and len(plan.steps) > 0
            and creation_steps == 0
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
