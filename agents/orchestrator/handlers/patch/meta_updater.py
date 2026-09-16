# agents/orchestrator/handlers/patch/meta_updater.py

"""
Mise à jour du contexte et des métadonnées après exécution.

Responsabilité unique : propager les résultats du pipeline
vers meta et ctx.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    CTX_LAST_PATCH_KEY,
    CTX_PATCH_DIFF_KEY,
    META_PATCHES_KEY,
    META_PATCH_DIFF_KEY,
    META_REVIEWS_KEY,
    META_TIMELINE_KEY,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def update_after_pipeline(
    ctx: Any,
    meta: dict[str, Any],
    result: Any,
    patch_meta: dict[str, Any],
) -> None:
    """
    Met à jour ctx et meta avec les résultats du pipeline.

    Args:
        ctx: Contexte
        meta: Métadonnées
        result: Résultat principal du pipeline
        patch_meta: Métadonnées du pipeline
    """
    # 1. Mettre à jour ctx.last_result
    if ctx is not None:
        ctx.last_result = result

    # 2. Extraire le dernier patch
    patches = patch_meta.get(META_PATCHES_KEY) or []
    last_patch = patches[-1] if patches else None

    # 3. Mettre à jour ctx.metadata
    _update_ctx_metadata(ctx, last_patch, patch_meta)

    # 4. Mettre à jour meta
    _update_meta(meta, patch_meta)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _update_ctx_metadata(
    ctx: Any,
    last_patch: Any,
    patch_meta: dict[str, Any],
) -> None:
    """Met à jour ctx.metadata."""
    if ctx is None:
        return

    if not hasattr(ctx, "metadata"):
        return

    ctx.metadata[CTX_LAST_PATCH_KEY] = last_patch
    ctx.metadata[CTX_PATCH_DIFF_KEY] = patch_meta.get(
        META_PATCH_DIFF_KEY,
        "",
    )


def _update_meta(
    meta: dict[str, Any],
    patch_meta: dict[str, Any],
) -> None:
    """Met à jour meta."""
    meta.setdefault(META_PATCHES_KEY, []).extend(
        patch_meta.get(META_PATCHES_KEY, [])
    )

    meta.setdefault(META_REVIEWS_KEY, []).extend(
        patch_meta.get(META_REVIEWS_KEY, [])
    )

    meta.setdefault(META_TIMELINE_KEY, []).extend(
        patch_meta.get(META_TIMELINE_KEY, [])
    )

    meta[META_PATCH_DIFF_KEY] = patch_meta.get(
        META_PATCH_DIFF_KEY,
        meta.get(META_PATCH_DIFF_KEY, ""),
    )
