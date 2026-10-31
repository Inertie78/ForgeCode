# tools/system/run_tests/sandbox.py

"""Résolution et validation du chemin de tests dans la sandbox."""

from __future__ import annotations

from pathlib import Path

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult

from .result import error_result


def resolve_test_path(
    tool: Tool,
    path: str,
) -> Path | ToolResult:
    """
    Résout et valide le chemin dans la sandbox.

    Le chemin peut être un **fichier** ou un **répertoire** :
    pytest accepte les deux (``pytest test_foo.py`` ou ``pytest tests/``).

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

    # Accept both files and directories — pytest handles both.
    if not (base.is_file() or base.is_dir()):
        return error_result(
            f"Test path is neither a file nor a directory: {path}",
            metadata={"path": path},
        )

    return base


# Backwards-compat alias (deprecated, use resolve_test_path).
resolve_test_directory = resolve_test_path


__all__ = ["resolve_test_path", "resolve_test_directory"]
