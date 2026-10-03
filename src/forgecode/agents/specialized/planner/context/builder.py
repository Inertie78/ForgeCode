# agents/specialized/planner/context/builder.py

"""
Construction du contexte pour le planner.

Responsabilité unique : construire le contexte depuis
le ContextManager et formater les fichiers pertinents.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

MAX_CONTEXT_FILES: int = 10
SCORE_FORMAT: str = "{:.2f}"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def build_context(
    context_manager: Any,
    user_input: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Construit le contexte et la liste des chemins autorisés.

    Args:
        context_manager: ContextManager (avec .build_context async)
        user_input: Demande utilisateur

    Returns:
        (context_files, allowed_paths)
    """
    context_files = await context_manager.build_context(user_input)

    allowed_paths = [
        cf["path"]
        for cf in context_files
    ]

    return context_files, allowed_paths


def build_context_snippet(
    context_files: list[dict[str, Any]],
) -> str:
    """
    Construit la partie du prompt contenant les fichiers pertinents.

    Args:
        context_files: Liste des fichiers de contexte

    Returns:
        Snippet formaté (une ligne par fichier)
    """
    return "\n".join(
        _format_context_file(cf)
        for cf in context_files[:MAX_CONTEXT_FILES]
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _format_context_file(
    cf: dict[str, Any],
) -> str:
    """Formate un fichier de contexte."""
    path = cf["path"]
    score = cf.get("score", 0.0)

    formatted_score = SCORE_FORMAT.format(score)

    return f"- {path} (score={formatted_score})"
