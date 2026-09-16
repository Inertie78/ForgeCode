# agents/specialized/planner/validators/edit/project_tools.py

"""
Validators pour les outils projet.

Outils :
    - summarize_project
    - analyze_dependencies
    - generate_architecture
    - find_symbol
"""

from __future__ import annotations

from typing import Any

from ...constants import DEFAULT_PATH


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_summarize_project(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step summarize_project."""
    return {
        "type": "edit",
        "tool": "summarize_project",
        "path": path or DEFAULT_PATH,
    }


def validate_analyze_dependencies(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step analyze_dependencies."""
    return {
        "type": "edit",
        "tool": "analyze_dependencies",
        "path": path or DEFAULT_PATH,
    }


def validate_generate_architecture(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step generate_architecture."""
    return {
        "type": "edit",
        "tool": "generate_architecture",
        "path": path or DEFAULT_PATH,
    }


def validate_find_symbol(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Valide un step find_symbol."""
    return {
        "type": "edit",
        "tool": "find_symbol",
        "path": path or DEFAULT_PATH,
        "symbol": step.get("symbol", ""),
    }
