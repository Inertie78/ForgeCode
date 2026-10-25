# benchmarks/agentic/workflow_orch/sandbox_helpers.py

"""Sandbox + debugger helpers for the orchestrated workflow.

Extracted from `runner.py` to keep that module under the Pylint
thresholds (R0912, R0914) and make the debugger loop independently
testable.

Public API:
    - run_sandbox_with_debugger : run the sandbox, invoke the debugger
      on failure, up to `max_attempts` times.
    - invoke_debugger           : single debugger invocation.

Internal helpers:
    - _extract_error_text     : best-effort extraction of an error message
    - _extract_code_from_result : extract code from a debugger result
    - _get_coding_llm         : locate a coding LLM in the orchestrator
    - _llm_from_components    : locate a coding LLM via components
    - _llm_from_agent         : extract `llm` attribute from an agent
"""

from __future__ import annotations

from typing import Any, Optional

from forgecode.benchmarks.agentic.sandbox import run_code
from forgecode.benchmarks.agentic.tasks import load_external_tests
from forgecode.core.logger import LoggerManager

from .extraction import _ExtractionResult


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS — error / code extraction
#
# Pure functions, no side effects. Extracted from `invoke_debugger`
# to keep it under the branch threshold (R0912).
# ---------------------------------------------------------------------------


def _extract_error_text(sandbox: Any) -> str:
    """Extract a human-readable error message from the sandbox.

    Tries (in order): stderr, error, external_error. Falls back to
    "Tests failed" if none is present.

    Args:
        sandbox: The sandbox result object.

    Returns:
        A non-empty error string.
    """
    return str(
        getattr(sandbox, "stderr", None)
        or getattr(sandbox, "error", None)
        or getattr(sandbox, "external_error", None)
        or "Tests failed"
    )


def _extract_code_from_result(result: Any) -> str | None:
    """Extract the new code from a debugger result.

    Handles two shapes:
        - str: returned as-is (stripped)
        - object with `.code` or `.new_code`: returned as-is (stripped)

    Args:
        result: The debugger result.

    Returns:
        The new code, or None if no code could be extracted.
    """
    if isinstance(result, str) and result.strip():
        return result.strip()

    new_code = getattr(result, "code", None) or getattr(
        result, "new_code", None
    )
    if isinstance(new_code, str) and new_code.strip():
        return new_code.strip()

    return None


# ---------------------------------------------------------------------------
# HELPERS — LLM lookup
#
# Fallback chain: components.agents -> components attrs -> orchestrator
# attrs -> model_manager. Extracted from `_get_coding_llm` to keep it
# under the branch threshold.
# ---------------------------------------------------------------------------


def _llm_from_agent(agent: Any) -> Any:
    """Return the `llm` attribute of `agent`, or None if absent.

    Args:
        agent: Any object (Agent or None).

    Returns:
        The `.llm` attribute, or None.
    """
    if agent is None:
        return None
    return getattr(agent, "llm", None)


def _llm_from_components(orchestrator: Any) -> Any:
    """Try to get a coding LLM from `orchestrator.components`.

    Looks first in `components.agents` (dict), then in
    `components.{coding,coder,coding_agent}` (attributes).

    Args:
        orchestrator: Orchestrator instance.

    Returns:
        A coding LLM, or None if not found.
    """
    components = getattr(orchestrator, "components", None)
    if components is None:
        return None

    # 1. Via components.agents (dict)
    agents = getattr(components, "agents", None)
    if isinstance(agents, dict):
        for key in ("coding", "coder", "coding_agent"):
            llm = _llm_from_agent(agents.get(key))
            if llm is not None:
                return llm

    # 2. Via components attributes (fallback)
    for attr in ("coding", "coder", "coding_agent"):
        llm = _llm_from_agent(getattr(components, attr, None))
        if llm is not None:
            return llm

    return None


def _get_coding_llm(orchestrator: Any) -> Any:
    """Locate a coding LLM in the orchestrator.

    Tries, in order:
        1. `orchestrator.components.agents` (dict)
        2. `orchestrator.components.{coding,coder,coding_agent}`
        3. `orchestrator.{coding,coder,coding_agent,_coding}`
        4. `orchestrator.model_manager` (last resort)

    Args:
        orchestrator: Orchestrator instance.

    Returns:
        A coding LLM, or None if not found anywhere.
    """
    # 1 + 2. Via components.
    llm = _llm_from_components(orchestrator)
    if llm is not None:
        return llm

    # 3. Via direct attributes on the orchestrator.
    for attr in ("coding", "coder", "coding_agent", "_coding"):
        llm = _llm_from_agent(getattr(orchestrator, attr, None))
        if llm is not None:
            return llm

    # 4. Via model_manager (last resort).
    model_manager = getattr(orchestrator, "model_manager", None)
    if model_manager is not None:
        try:
            name = model_manager.get_current()
            if name:
                return model_manager.get(name)
        except Exception:  # noqa: BLE001
            pass

    return None


# ---------------------------------------------------------------------------
# PUBLIC API — debugger
# ---------------------------------------------------------------------------


async def invoke_debugger(
    orchestrator: Any,
    code: str,
    tests: str,
    sandbox: Any,
) -> Optional[str]:
    """Invoke the debugger (via `roles.run_debugger`) to fix the code.

    Args:
        orchestrator: Orchestrator instance (to locate a coding LLM).
        code: Current (failing) code.
        tests: Test code (passed verbatim to the debugger).
        sandbox: Sandbox result (used to extract an error message).

    Returns:
        The new code, or None if the debugger produced nothing.
    """
    try:
        from forgecode.benchmarks.agentic.roles import run_debugger
    except ImportError:
        logger.warning("⚠️ [BENCH] run_debugger not available")
        return None

    llm = _get_coding_llm(orchestrator)
    if llm is None:
        logger.warning("⚠️ [BENCH] No coding LLM available for debugger")
        return None

    error_text = _extract_error_text(sandbox)

    result = await run_debugger(
        llm=llm, code=code, tests=tests, error=error_text,
    )

    return _extract_code_from_result(result)


# ---------------------------------------------------------------------------
# PUBLIC API — sandbox loop
# ---------------------------------------------------------------------------


async def run_sandbox_with_debugger(
    extraction: _ExtractionResult,
    tests: str,
    task: dict[str, Any],
    timeout_s: float,
    orchestrator: Any,
    max_attempts: int = 2,
) -> None:
    """Run the sandbox (LLM + external tests), with debugger loop on failure.

    If `sandbox.passed` is False after the first attempt, the debugger
    is invoked to fix the code; we then re-extract and re-run the
    sandbox. Up to `max_attempts` attempts.

    The final result is attached to `extraction.code_step.sandbox`.

    Args:
        extraction: Extraction result (holds `code`, `extra_files`, etc.).
        tests: Test code.
        task: Task dict (used to load external tests).
        timeout_s: Sandbox timeout, in seconds.
        orchestrator: Orchestrator instance (passed to the debugger).
        max_attempts: Maximum number of sandbox attempts.
    """
    external_tests = load_external_tests(task)

    for attempt in range(1, max_attempts + 1):
        logger.info(
            "🧪 [BENCH] Sandbox attempt %d/%d", attempt, max_attempts
        )

        sandbox = await run_code(
            extraction.code,
            tests,
            external_tests,
            timeout_s=timeout_s,
            extra_files=extraction.extra_files,
        )

        if extraction.code_step is not None:
            extraction.code_step.sandbox = sandbox

        if sandbox.passed:
            logger.info(
                "✅ [BENCH] Sandbox passed (attempt %d/%d)",
                attempt, max_attempts,
            )
            return

        if sandbox.external_passed is False:
            logger.warning(
                "🔴 [BENCH] external_tests ON ÉCHOUÉ :\n"
                "  external_error = %s\n"
                "  external_output (tronqué 2000 chars) :\n%s",
                sandbox.external_error,
                (sandbox.external_output or "")[:2000],
            )

        if attempt >= max_attempts:
            logger.warning(
                "⚠️ [BENCH] Sandbox failed after %d attempts, giving up",
                max_attempts,
            )
            return

        try:
            new_code = await invoke_debugger(
                orchestrator=orchestrator,
                code=extraction.code,
                tests=tests,
                sandbox=sandbox,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("⚠️ [BENCH] Debugger failed: %s", exc)
            return

        if not new_code or new_code == extraction.code:
            logger.warning(
                "⚠️ [BENCH] Debugger returned no change, giving up"
            )
            return

        logger.info(
            "🔧 [BENCH] Debugger produced new code (length=%d)",
            len(new_code),
        )
        extraction.code = new_code


__all__ = [
    "run_sandbox_with_debugger",
    "invoke_debugger",
]
