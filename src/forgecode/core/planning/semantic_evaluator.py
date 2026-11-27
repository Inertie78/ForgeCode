# core/planning/semantic_evaluator.py

"""SemanticEvaluator — decide whether a diff satisfies an objective.

The evaluator is deliberately thin: it

1. extracts concrete examples from the objective (regex + markdown),
2. executes them in the workspace,
3. renders one adversarial prompt from
   ``prompts/planning/SEMANTIC_EVALUATE.md``,
4. asks the LLM for one strict JSON object,
5. parses and validates it into an :class:`EvaluationResult`.

It does **not** touch the filesystem beyond running examples in
``cwd``, and it does not call any tool. The adversariality comes
from the prompt, not from the LLM instance (journal D3).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from forgecode.core.exceptions import LLMError
from forgecode.core.logger import LoggerManager
from forgecode.core.planning.evaluation import (
    _EVAL_SCHEMA,
    EvaluationError,
    EvaluationResult,
    parse_evaluation_json,
)
from forgecode.core.planning.example_runner import run_examples
from forgecode.models.core.base import BaseLLM
from forgecode.prompts import get_prompt_path
from forgecode.utils.prompts.manager import PromptManager


logger = LoggerManager.get_logger(__name__)


_PROMPT_NAME = "SEMANTIC_EVALUATE"

# Regexes for example extraction. Ordered by specificity.
_FENCED_BLOCK_RE = re.compile(
    r"^```(?P<lang>[A-Za-z0-9_+-]*)\s*\n(?P<body>.*?)\n```",
    re.MULTILINE | re.DOTALL,
)
_SHELL_LINE_RE = re.compile(r"^\s*[$>]\s+(?P<cmd>.+)$", re.MULTILINE)

# Only these fenced languages are treated as runnable.
_RUNNABLE_LANGS = frozenset({"bash", "sh", "shell", "console", "python", "py"})

# Per-example subprocess timeout (seconds).
_EXAMPLE_TIMEOUT = 30.0


class SemanticEvaluator:
    """Evaluate whether a diff satisfies an objective.

    Args:
        llm: The language model. Any :class:`BaseLLM` subclass
            works (``LazyLLM``, ``OllamaLLM``, ``LlamaCppLLM``,
            test doubles). The evaluator does not check that this
            instance differs from the planner's — adversariality is
            carried by the prompt (journal D3).
        prompt_manager: Optional pre-built manager. When omitted, a
            manager rooted at ``prompts/planning`` is created, for
            consistency with
            :class:`~forgecode.core.planning.autonomous_planner.AutonomousPlanner`
            (journal D8).
    """

    def __init__(
        self,
        llm: BaseLLM,
        prompt_manager: PromptManager | None = None,
    ) -> None:
        self._llm = llm
        self._prompt_manager = (
            prompt_manager
            if prompt_manager is not None
            else PromptManager(base_path=str(get_prompt_path("planning")))
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def evaluate(
        self,
        objective: str,
        diff: str,
        tests_passed: bool,
        workspace: Path | None = None,
    ) -> EvaluationResult:
        """Evaluate ``diff`` against ``objective``.

        Args:
            objective: The user's original request, verbatim.
            diff: The produced diff. May be empty for non-editing
                steps.
            tests_passed: Whether the project's test suite is green.
                Kept as a strict ``bool`` (journal D6).
            workspace: Directory in which to run extracted examples.
                When omitted, examples are extracted but not
                executed (the resulting ``EvaluationResult`` has an
                empty ``examples_run``).

        Returns:
            A frozen :class:`EvaluationResult`.

        Raises:
            LLMError: If the LLM response is empty or not valid
                JSON.
            EvaluationError: If the parsed JSON violates the
                expected schema.
        """
        examples = self._extract_examples(objective)

        if workspace is not None and examples:
            examples_run = await run_examples(
                examples, workspace, timeout=_EXAMPLE_TIMEOUT
            )
        else:
            examples_run = []

        prompt = self._build_evaluation_prompt(
            objective=objective,
            diff=diff,
            tests_passed=tests_passed,
            examples_run=examples_run,
        )

        request = self._llm.build_request(
            system_prompt="",
            messages=[{"role": "user", "content": prompt}],
        )
        response = await self._llm.complete(request)

        if not response.text or not response.text.strip():
            raise LLMError("LLM returned an empty response")

        result = self._parse_llm_response(response.text)
        # Attach the real ExampleRun tuple (the LLM only saw a
        # rendered string; it must not be trusted to reconstruct
        # exit codes).
        result = EvaluationResult(
            satisfied=result.satisfied,
            reasons=result.reasons,
            confidence=result.confidence,
            examples_run=tuple(examples_run),
        )

        logger.debug(
            "SemanticEvaluator: satisfied=%s, confidence=%.2f, "
            "%d example(s)",
            result.satisfied,
            result.confidence,
            len(result.examples_run),
        )
        return result

    # ------------------------------------------------------------------
    # Example extraction
    # ------------------------------------------------------------------

    def _extract_examples(self, objective: str) -> list[str]:
        """Extract runnable commands from ``objective``.

        Two sources are recognised:

        * fenced blocks tagged ``bash``, ``sh``, ``shell``,
          ``console``, ``python`` or ``py``;
        * lines starting with ``$ `` or ``> `` (classic shell
          prompt prefixes).

        Untagged fenced blocks are ignored: they are too ambiguous
        (input or expected output?).

        Python snippets are wrapped in ``python -c``; shell
        snippets are returned verbatim.

        Returns:
            Commands ready to be passed to
            :func:`~forgecode.core.planning.example_runner.run_example`.
        """
        commands: list[str] = []

        for match in _FENCED_BLOCK_RE.finditer(objective):
            lang = match.group("lang").lower()
            body = match.group("body").strip()
            if not body:
                continue
            if lang not in _RUNNABLE_LANGS:
                continue
            if lang in {"python", "py"}:
                commands.append(_python_c_command(body))
            else:
                commands.extend(_split_shell_lines(body))

        for match in _SHELL_LINE_RE.finditer(objective):
            commands.append(match.group("cmd").strip())

        # Preserve first-seen order, drop blanks and duplicates.
        seen: set[str] = set()
        unique: list[str] = []
        for cmd in commands:
            cmd = cmd.strip()
            if not cmd or cmd in seen:
                continue
            seen.add(cmd)
            unique.append(cmd)
        return unique

    # ------------------------------------------------------------------
    # Prompt building
    # ------------------------------------------------------------------

    def _build_evaluation_prompt(
        self,
        objective: str,
        diff: str,
        tests_passed: bool,
        examples_run: list[Any],
    ) -> str:
        """Render ``SEMANTIC_EVALUATE.md`` with the given context."""
        examples_text = "\n".join(
            f"  - `{run.example}` -> "
            f"{'PASS' if run.exit_code == 0 else 'FAIL'}: "
            f"{run.output.strip()[:200]}"
            for run in examples_run
        )
        return self._prompt_manager.render(
            _PROMPT_NAME,
            OBJECTIVE=objective,
            DIFF=diff if diff else "(empty)",
            TESTS_PASSED="true" if tests_passed else "false",
            EXAMPLES_RUN=examples_text or "(empty)",
            PROJECT_SUMMARY="(not provided)",
            SCHEMA=_EVAL_SCHEMA,
        )

    # ------------------------------------------------------------------
    # Response parsing
    # ------------------------------------------------------------------

    def _parse_llm_response(self, text: str) -> EvaluationResult:
        """Parse ``text`` into a validated :class:`EvaluationResult`.

        Transport errors (non-JSON) are surfaced as :class:`LLMError`
        so callers can distinguish "LLM misbehaved" from "LLM
        returned a structurally invalid object". The latter is an
        :class:`EvaluationError`.
        """
        from forgecode.core.planning.evaluation import (
            evaluation_from_dict,
        )

        # Strip a single pair of surrounding code fences if the LLM
        # ignored the instruction. We do *not* attempt to repair
        # prose: a response with leading text is a schema violation.
        stripped = text.strip()
        try:
            data = parse_evaluation_json(stripped)
        except EvaluationError as exc:
            # Re-classify a pure JSON syntax error as LLMError, per
            # the module's documented contract.
            raise LLMError(f"LLM response is not valid JSON: {exc}") from exc

        return evaluation_from_dict(data)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _python_c_command(body: str) -> str:
    """Wrap a Python snippet so it runs via ``python -c``."""
    escaped = body.replace('"', '\\"')
    return f'python -c "{escaped}"'


def _split_shell_lines(body: str) -> list[str]:
    """Split a shell block into one command per non-empty line."""
    lines: list[str] = []
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)
    return lines
