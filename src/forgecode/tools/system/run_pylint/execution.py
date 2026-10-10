# tools/system/run_pylint/execution.py

"""Exécution subprocess de pylint dans la sandbox.

Utilise `--output-format=json2` (pylint >= 2.16) qui expose :
    - messages structurés (pour le rapport)
    - statistics.score (score numérique direct)

Un seul subprocess, pas de parsing fragile, pas de version-dépendance.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from forgecode.tools.base_tool import ToolResult

from .result import error_result


async def execute_pylint(
    target: Path,
    cwd: Path,
    timeout: int,
) -> tuple[str, str, int] | ToolResult:
    """
    Lance pylint sur `target` depuis `cwd` en mode json2.

    Retourne :
        (stdout_json, stderr, returncode)
        ToolResult(success=False) si pylint n'a pas pu être lancé
        ou si timeout.
    """
    command = [
        "pylint",
        "--output-format=json2",
        "--persistent=n",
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
            "pylint is not installed or not in PATH",
            metadata={"command": " ".join(command), "cwd": str(cwd)},
        )
    except PermissionError as exc:
        return error_result(
            f"Permission denied when launching pylint: {exc}",
            metadata={"command": " ".join(command), "cwd": str(cwd)},
        )
    except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
        return error_result(
            f"Failed to launch pylint: {exc}",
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
            f"pylint timed out after {timeout}s",
            metadata={
                "command": " ".join(command),
                "cwd": str(cwd),
                "timeout": timeout,
            },
        )
    except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
        await _terminate(process)
        return error_result(
            f"pylint execution failed: {exc}",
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
    """Tue un processus pylint interrompu."""
    try:
        process.kill()
    except ProcessLookupError:
        return
    try:
        await process.communicate()
    except Exception:  # noqa: BLE001 — pylint: disable=broad-except
        pass


__all__ = ["execute_pylint"]
