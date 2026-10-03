# agents/specialized/planner/validators/edit/filesystem_tools.py

"""
Validators pour les outils filesystem.

Outils :
    - delete_file
    - create_directory
    - list_files (redirige vers type='list')
"""

from __future__ import annotations

from typing import Any

from ...constants import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_PATH,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_delete_file(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step delete_file."""
    return {
        "type": "edit",
        "tool": "delete_file",
        "path": path or DEFAULT_PATH,
    }


def validate_create_directory(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step create_directory."""
    return {
        "type": "edit",
        "tool": "create_directory",
        "path": path or DEFAULT_PATH,
    }


def validate_list_files(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step list_files (redirige vers type='list')."""
    return {
        "type": "list",
        "tool": "list_files",
        "path": path or DEFAULT_PATH,
        "max_depth": step.get("max_depth", DEFAULT_MAX_DEPTH),
        "include_dirs": step.get("include_dirs", False),
    }
