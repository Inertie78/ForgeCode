# core/planning/example_runner.py

"""Execute concrete examples extracted from an objective.

The subprocess pattern is deliberately reimplemented here rather than
reused from :mod:`forgecode.tools.system.run_tests.execution`, which
is coupled to pytest and to the tool layer (see journal D2). The
duplication is ~40 lines of well-understood code.

Security posture (journal L8): ``asyncio.create_subprocess_exec``
is used *without* a shell, so shell metacharacters are literal
arguments — not injection vectors. This is not an OS-level sandbox
(no seccomp, no namespaces); it is the expected level of isolation
for a local developer tool. Callers who do not want examples to run
must not call this module.
"""

from __future__ import annotations

import asyncio
import shlex
from pathlib import Path

from forgecode.core.logger import LoggerManager
from forgecode.core.planning.evaluation import ExampleRun


logger = LoggerManager.get_logger(__name__)


# Hard cap so a runaway process cannot flood the prompt.
_MAX_OUTPUT_CHARS = 4000

# Exit code used for timeout and launch failures, so that ``0``
# unambiguously means success.
_EXIT_TIMEOUT = -1
_EXIT_LAUNCH_FAILURE = -2


async def run_example(
    example: str,
    cwd: Path,
    timeout: float = 30.0,
) -> ExampleRun:
    """Execute one example command and capture its outcome.

    Args:
        example: The command as extracted from the objective. Split
            with :func:`shlex.split`; shell metacharacters are *not*
            interpreted.
        cwd: Working directory for the subprocess.
        timeout: Wall-clock timeout in seconds.

    Returns:
        An :class:`ExampleRun` describing the outcome. Never raises
        for a failing example: failures are data, not errors.
    """
    start = asyncio.get_event_loop().time()
    try:
        tokens = shlex.split(example)
    except ValueError as exc:
        return ExampleRun(
            example=example,
            output=f"failed to parse example: {exc}",
            exit_code=_EXIT_LAUNCH_FAILURE,
            duration_ms=_elapsed_ms(start),
        )

    if not tokens:
        return ExampleRun(
            example=example,
            output="empty example",
            exit_code=_EXIT_LAUNCH_FAILURE,
            duration_ms=_elapsed_ms(start),
        )

    try:
        process = await asyncio.create_subprocess_exec(
            *tokens,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError:
        return ExampleRun(
            example=example,
            output=f"command not found: {tokens[0]}",
            exit_code=_EXIT_LAUNCH_FAILURE,
            duration_ms=_elapsed_ms(start),
        )
    except Exception as exc:  # noqa: BLE001 — launch failures are data
        return ExampleRun(
            example=example,
            output=f"failed to launch: {exc}",
            exit_code=_EXIT_LAUNCH_FAILURE,
            duration_ms=_elapsed_ms(start),
        )

    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=timeout,
        )
    except asyncio.TimeoutError:
        await _terminate(process)
        return ExampleRun(
            example=example,
            output=f"timeout after {timeout}s",
            exit_code=_EXIT_TIMEOUT,
            duration_ms=_elapsed_ms(start),
        )
    except Exception as exc:  # noqa: BLE001 — communication failures are data
        await _terminate(process)
        return ExampleRun(
            example=example,
            output=f"communication failed: {exc}",
            exit_code=_EXIT_LAUNCH_FAILURE,
            duration_ms=_elapsed_ms(start),
        )

    combined = _combine(stdout, stderr)
    return ExampleRun(
        example=example,
        output=combined,
        exit_code=process.returncode if process.returncode is not None else -1,
        duration_ms=_elapsed_ms(start),
    )


async def run_examples(
    examples: list[str],
    cwd: Path,
    timeout: float = 30.0,
) -> list[ExampleRun]:
    """Run ``examples`` sequentially and return their outcomes.

    Sequential execution is intentional: examples are typically
    order-dependent (e.g. ``pytest`` then ``python -c`` reading its
    artifact) and running them concurrently would obscure causality
    in the resulting log.

    Args:
        examples: Commands to execute, in extraction order.
        cwd: Working directory for every subprocess.
        timeout: Per-example wall-clock timeout in seconds.

    Returns:
        One :class:`ExampleRun` per input example, in the same order.
    """
    results: list[ExampleRun] = []
    for example in examples:
        result = await run_example(example, cwd, timeout)
        results.append(result)
        logger.debug(
            "example %r -> exit=%d, %dms, %d chars",
            example[:60],
            result.exit_code,
            result.duration_ms,
            len(result.output),
        )
    return results


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _elapsed_ms(start: float) -> int:
    """Milliseconds elapsed since ``start``."""
    return int((asyncio.get_event_loop().time() - start) * 1000)


def _combine(stdout: bytes, stderr: bytes) -> str:
    """Merge stdout and stderr, truncate, and decode defensively."""
    combined = (stdout or b"") + (stderr or b"")
    if len(combined) > _MAX_OUTPUT_CHARS:
        combined = combined[:_MAX_OUTPUT_CHARS] + b"\n... [truncated]"
    return combined.decode("utf-8", errors="replace")


async def _terminate(process: asyncio.subprocess.Process) -> None:
    """Terminate ``process``, then kill it if it does not exit."""
    if process.returncode is not None:
        return
    try:
        process.terminate()
    except ProcessLookupError:
        return
    try:
        await asyncio.wait_for(process.wait(), timeout=2.0)
    except asyncio.TimeoutError:
        try:
            process.kill()
        except ProcessLookupError:
            pass
        await process.wait()
