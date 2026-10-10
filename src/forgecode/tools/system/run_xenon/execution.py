# tools/system/run_xenon/execution.py

"""Exécution subprocess de radon cc dans la sandbox."""

from __future__ import annotations

import asyncio
from pathlib import Path

from forgecode.tools.base_tool import ToolResult

from .result import error_result


async def execute_radon(
    target: Path,
    cwd: Path,
    timeout: int,
) -> tuple[str, str, int] | ToolResult:
    """
    Lance `radon cc --json` sur `target` depuis `cwd`.

    Retourne :
        (stdout, stderr, returncode) en cas de succès d'exécution
        ToolResult(success=False) si radon n'a pas pu être lancé
        ou si timeout.
    """
    command = [
        "radon",
        "cc",
        "--json",
        "--min",
        "A",
        str(target),
    ]

    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

    except FileNotFoundError:
        return error_result(
            "radon is not installed or not in PATH",
            metadata={"command": " ".join(command), "cwd": str(cwd)},
        )
    except PermissionError as exc:
        return error_result(
            f"Permission denied when launching radon: {exc}",
            metadata={"command": " ".join(command), "cwd": str(cwd)},
        )
    except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
        return error_result(
            f"Failed to launch radon: {exc}",
            metadata={
                "command": " ".join(command),
                "cwd": str(cwd),
                "exception_type": type(exc).__name__,
            },
        )

    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(), timeout=timeout
        )

    except asyncio.TimeoutError:
        await _terminate(process)
        return error_result(
            f"radon timed out after {timeout}s",
            metadata={
                "command": " ".join(command),
                "cwd": str(cwd),
                "timeout": timeout,
            },
        )
    except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
        await _terminate(process)
        return error_result(
            f"radon execution failed: {exc}",
            metadata={
                "command": " ".join(command),
                "cwd": str(cwd),
                "exception_type": type(exc).__name__,
            },
        )

    return (
        (stdout or b"").decode("utf-8", errors="replace"),
        (stderr or b"").decode("utf-8", errors="replace"),
        process.returncode if process.returncode is not None else -1,
    )


async def _terminate(process: asyncio.subprocess.Process) -> None:
    """Tue un processus radon interrompu."""
    try:
        process.kill()
    except ProcessLookupError:
        return
    try:
        await process.communicate()
    except Exception:  # noqa: BLE001 — pylint: disable=broad-except
        pass


__all__ = ["execute_radon"]
