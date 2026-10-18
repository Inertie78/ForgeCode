# benchmarks/agentic/workflow_orch/sandbox_helpers.py

"""Sandbox + debugger helpers for the orchestrated workflow.

Extracted from `runner.py` to keep that module under the Pylint
thresholds (R0912, R0914) and make the debugger loop independently
testable.
"""

from __future__ import annotations

from typing import Any, Optional

from forgecode.benchmarks.agentic.sandbox import run_code
from forgecode.benchmarks.agentic.tasks import load_external_tests
from forgecode.core.logger import LoggerManager

from .extraction import _ExtractionResult


logger = LoggerManager.get_logger(__name__)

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
    is invoked to fix the code; we then re-extract and re-run the sandbox.
    Up to `max_attempts` attempts.

    The final result is attached to `extraction.code_step.sandbox`.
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


async def invoke_debugger(
    orchestrator: Any,
    code: str,
    tests: str,
    sandbox: Any,
) -> Optional[str]:
    """Call the debugger (via `roles.run_debugger`) to fix the code.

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

    error_text = (
        getattr(sandbox, "stderr", None)
        or getattr(sandbox, "error", None)
        or getattr(sandbox, "external_error", None)
        or "Tests failed"
    )

    result = await run_debugger(
        llm=llm, code=code, tests=tests, error=str(error_text),
    )

    if isinstance(result, str) and result.strip():
        return result.strip()

    new_code = getattr(result, "code", None) or getattr(
        result, "new_code", None
    )
    if isinstance(new_code, str) and new_code.strip():
        return new_code.strip()

    return None


def _llm_from_agent(agent: Any) -> Any:
    """Return the `llm` attribute of `agent`, or None if absent."""
    if agent is None:
        return None
    return getattr(agent, "llm", None)


def _llm_from_components(orchestrator: Any) -> Any:
    """Try to get a coding LLM from `orchestrator.components.agents`.

    Extracted from `_get_coding_llm` (R0912): the two dict + attribute
    scans are isolated so the caller stays under the branch threshold.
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
    """Get an LLM for the debugger (coding role).

    Tries, in order:
      1. `orchestrator.components.agents` (dict) — the real path.
      2. `orchestrator.components.{coding,coder,coding_agent}` — fallback.
      3. `orchestrator.{coding,coder,coding_agent,_coding}` — direct.
      4. `orchestrator.model_manager` — last resort.
    """
    # 1 + 2. Via components (extracted to keep this under R0912).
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


__all__ = [
    "run_sandbox_with_debugger",
    "invoke_debugger",
]
