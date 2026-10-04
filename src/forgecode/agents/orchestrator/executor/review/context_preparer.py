# agents/orchestrator/executor/review/context_preparer.py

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


def prepare_review_context(ctx: Any) -> None:
    """
    Prépare ctx.metadata pour le ReviewerAgent.

    Copie last_patch → patch (normalisé : "" → None)
    Copie patch_diff → diff (normalisé : "" → None)
    """
    if ctx is None:
        return
    if not hasattr(ctx, "metadata"):
        return

    patch = _get_metadata(ctx, CTX_LAST_PATCH_KEY, None)
    diff = _get_metadata(ctx, CTX_PATCH_DIFF_KEY, None)

    # Normaliser : "" → None (absence claire)
    if not patch:
        patch = None
    if not diff:
        diff = None

    ctx.metadata[CTX_PATCH_KEY] = patch
    ctx.metadata[CTX_DIFF_KEY] = diff


def _get_metadata(ctx: Any, key: str, default: Any) -> Any:
    try:
        return ctx.metadata.get(key, default)
    except (AttributeError, TypeError):
        return default


__all__ = ["prepare_review_context"]
