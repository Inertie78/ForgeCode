# agents/orchestrator/handlers/review/context_preparer.py

"""
Préparation du contexte avant l'exécution du reviewer.

Responsabilité unique : copier les métadonnées nécessaires
dans ctx.metadata.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    CTX_DIFF_KEY,
    CTX_LAST_PATCH_KEY,
    CTX_PATCH_DIFF_KEY,
    CTX_PATCH_KEY,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def prepare_review_context(ctx: Any) -> None:
    """
    Prépare ctx.metadata pour le ReviewerAgent.

    Copie last_patch → patch
    Copie patch_diff → diff

    Args:
        ctx: Contexte de l'agent
    """
    if ctx is None:
        return

    if not hasattr(ctx, "metadata"):
        return

    patch = _get_metadata(ctx, CTX_LAST_PATCH_KEY, "")
    diff = _get_metadata(ctx, CTX_PATCH_DIFF_KEY, "")

    ctx.metadata[CTX_PATCH_KEY] = patch
    ctx.metadata[CTX_DIFF_KEY] = diff


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_metadata(
    ctx: Any,
    key: str,
    default: Any,
) -> Any:
    """Récupère une valeur de ctx.metadata avec default."""
    try:
        return ctx.metadata.get(key, default)
    except (AttributeError, TypeError):
        return default
