# tools/system/run_tests/sandbox.py

"""Résolution et validation du dossier de tests dans la sandbox."""

from __future__ import annotations

from pathlib import Path

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult

from .result import error_result


def resolve_test_directory(
    tool: Tool,
    path: str,
) -> Path | ToolResult:
    """
    Résout et valide le dossier dans la sandbox.

    Retourne un Path si valide, un ToolResult d'erreur sinon.
    """
    sandbox = tool.get_sandbox()

    if sandbox is None:
        return error_result(
            "RunTestsTool: sandbox not initialized",
            metadata={"path": path},
        )

    try:
        base = sandbox.resolve(path)
    except SandboxError as exc:
        return error_result(
            str(exc),
            metadata={"path": path},
        )
    except Exception as exc:
        return error_result(
            f"Failed to resolve test path: {exc}",
            metadata={
                "path": path,
                "exception_type": type(exc).__name__,
            },
        )

    if not base.exists():
        return error_result(
            f"Path not found for tests: {path}",
            metadata={"path": path},
        )

    if not base.is_dir():
        return error_result(
            f"Test path is not a directory: {path}",
            metadata={"path": path},
        )

    return base


__all__ = ["resolve_test_directory"]
