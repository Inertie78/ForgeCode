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

from forgecode.core.exceptions import LLMError
from forgecode.core.indexer import (
    FileAnalysis,
    ProjectSummary,
    build_project_summary_with_analyses,
    render_markdown,
)
from forgecode.core.logger import LoggerManager
from forgecode.core.planning.plan import (
    MAX_PLAN_STEPS,
    Plan,
    PlanError,
    plan_from_dict,
    plan_to_dict,
    validate_plan,
)
from forgecode.core.planning.plan_targeting import target_files
from forgecode.core.planning.repo_map_helper import build_repo_map_text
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
        repo_map_enabled: bool = True,
        repo_map_budget: int = 2000,
    ) -> None:
        """Initialise le planner.

        Args:
            llm: Le LLM utilisé pour produire les plans.
            memory: Mémoire procédurale optionnelle (D34.2-03). Si
                ``None``, le planner se comporte comme en 34.1 (pas
                de section ``SIMILAR PLANS`` dans le prompt).
            recall_k: Nombre de plans similaires à injecter (D34.2-03).
                ``0`` désactive le recall sans changer la signature.
            allow_unknown_files: Si ``True``, ``target_files`` est
                désactivé (objectifs hors workspace, D34.4-01).
            repo_map_enabled: Si ``True`` (défaut), la Repo Map est
                injectée dans le prompt (concaténée au
                ``PROJECT_SUMMARY``).
            repo_map_budget: Budget tokens de la Repo Map
                (défaut 2000, aligné sur ``ContextManager``).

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
        self._repo_map_enabled = repo_map_enabled
        self._repo_map_budget = repo_map_budget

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

        summary, analyses = build_project_summary_with_analyses(
            str(workspace)
        )
        repo_map_text = (
            self._build_repo_map_text(analyses, summary)
            if self._repo_map_enabled
            else ""
        )
        prompt = await self._build_prompt(objective, summary, repo_map_text)

        request = self._llm.build_request(
            system_prompt="",
            messages=[{"role": "user", "content": prompt}],
        )
        response = await self._llm.complete(request)

        if not response.text or not response.text.strip():
            raise LLMError("LLM returned an empty response")

        plan = self._parse_llm_response(response.text)
        # D34.4-01 : target_files filtre les fichiers inconnus de
        # l'indexeur, sauf si allow_unknown_files=True (objectifs
        # hors workspace, ex: /tmp/hello.txt).
        if not self._allow_unknown_files:
            plan = target_files(plan, summary)
        else:
            logger.info(
                "AutonomousPlanner: target_files skipped "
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
    # Repo Map (délégué à repo_map_helper)
    # ------------------------------------------------------------------

    def _build_repo_map_text(
        self,
        analyses: list[FileAnalysis],
        summary: ProjectSummary,
    ) -> str:
        """Construit le texte Repo Map (délègue à repo_map_helper)."""
        return build_repo_map_text(
            analyses,
            summary,
            budget_tokens=self._repo_map_budget,
        )

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    async def _build_prompt(
        self,
        objective: str,
        summary: ProjectSummary,
        repo_map_text: str = "",
    ) -> str:
        """Render the planning prompt for ``objective``.

        Args:
            objective: The user's high-level goal, verbatim.
            summary: The project summary (used for markdown rendering).
            repo_map_text: Optional Repo Map text (already rendered).
                Concatenated to the ``PROJECT_SUMMARY`` block when
                non-empty. Empty string = no Repo Map (disabled or
                failed).

        Raises:
            LLMError: if the prompt template is missing. This is a
                deployment bug, not an LLM failure, but LLMError
                keeps the failure at the same boundary.
        """
        similar_plans_block = await self._build_similar_plans_block(objective)

        project_summary = render_markdown(summary)
        if repo_map_text:
            project_summary = f"{project_summary}\n\n{repo_map_text}"

        rendered = self._prompt_manager.render(
            _PROMPT_NAME,
            OBJECTIVE=objective,
            PROJECT_SUMMARY=project_summary,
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

__all__ = ["AutonomousPlanner"]
