# agents/specialized/planner/validators/edit/read_tools.py

"""
Validators pour les outils de lecture.

Outils :
    - read_file (redirige vers type='read')
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_read_file(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """
    Valide un step read_file.

    Redirige vers type='read' (pas 'edit').
    """
    return {
        "type": "read",
        "tool": "read_file",
        "path": path,
    }
