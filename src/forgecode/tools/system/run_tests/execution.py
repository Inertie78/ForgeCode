# tools/system/run_tests/execution.py

"""Exécution du subprocess pytest avec timeout."""

from __future__ import annotations

import asyncio
from pathlib import Path

from forgecode.tools.base_tool import ToolResult

from .result import error_result


def build_command(
    report_path: Path,
    target: Path | None = None,
) -> list[str]:
    """Construit la commande pytest.

    Args:
        report_path: Chemin du rapport JUnit XML.
        target: Fichier ou répertoire à tester. ``None`` = tout le cwd.

    Returns:
        La liste d'arguments pour ``pytest``.
    """
    command = [
        "pytest",
        "-q",
        f"--junitxml={report_path}",
    ]
    if target is not None:
        command.append(str(target))
    return command


async def execute_tests(
    command: list[str],
    cwd: Path,
    timeout: int,
) -> tuple[bytes, bytes, int | None] | ToolResult:
    """Lance pytest et récupère sa sortie."""
    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError:
        return error_result(
            "pytest command not found. Make sure pytest is installed.",
            metadata={"cwd": str(cwd)},
        )
    except Exception as exc:
        return error_result(
            f"Failed to start pytest: {exc}",
            metadata={
                "cwd": str(cwd),
                "exception_type": type(exc).__name__,
            },
        )

    return await _communicate(process=process, cwd=cwd, timeout=timeout)


async def _communicate(
    process: asyncio.subprocess.Process,
    cwd: Path,
    timeout: int,
) -> tuple[bytes, bytes, int | None] | ToolResult:
    """Attend la fin du processus avec timeout."""
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=timeout,
        )
    except asyncio.TimeoutError:
        await _terminate_process(process)
        return error_result(
            f"Tests timed out after {timeout}s",
            metadata={"cwd": str(cwd), "timeout": timeout},
        )
    except Exception as exc:
        await _terminate_process(process)
        return error_result(
            f"Test execution failed: {exc}",
            metadata={
                "cwd": str(cwd),
                "exception_type": type(exc).__name__,
            },
        )

    return (
        stdout or b"",
        stderr or b"",
        process.returncode,
    )


async def _terminate_process(
    process: asyncio.subprocess.Process,
) -> None:
    """Arrête proprement un processus."""
    try:
        process.kill()
    except ProcessLookupError:
        return

    try:
        await process.communicate()
    except Exception:
        pass


__all__ = ["build_command", "execute_tests"]
