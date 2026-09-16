# agents/specialized/planner/validators/edit/git_tools.py

"""
Validators pour les outils git.

Outils :
    - git_status
    - git_diff
"""

from __future__ import annotations

from typing import Any

from ...constants import DEFAULT_PATH


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_git_status(
    step: dict[str, Any],
) -> dict[str, Any]:
    """Valide un step git_status."""
    return {
        "type": "edit",
        "tool": "git_status",
        "path": step.get("path", DEFAULT_PATH),
    }


def validate_git_diff(
    step: dict[str, Any],
) -> dict[str, Any]:
    """Valide un step git_diff."""
    return {
        "type": "edit",
        "tool": "git_diff",
        "path": step.get("path", DEFAULT_PATH),
    }
