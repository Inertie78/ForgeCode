# agents/specialized/reviewer/content_fetcher/metadata_fetcher.py

from __future__ import annotations

import json
import os
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _looks_like_unified_diff(text: str) -> bool:
    """Return True if `text` looks like a unified diff."""
    if not isinstance(text, str):
        return False
    stripped = text.lstrip()
    return (
        stripped.startswith("---")
        or stripped.startswith("+++")
        or stripped.startswith("@@")
        or stripped.startswith("diff --git")
    )


# ---------------------------------------------------------------------------
# PATCH FETCHING
# ---------------------------------------------------------------------------

def _fetch_patch(metadata: dict[str, Any]) -> str | None:
    """Récupère le patch depuis metadata['patch'].

    Supporte trois formats :
        - dict (déjà désérialisé) → json.dumps
        - unified diff (str) → retourné tel quel
        - string JSON → parsée puis sérialisée
    """
    patch = metadata.get("patch")
    if not patch:
        return None

    logger.debug("🔍 [REVIEWER] SOURCE: metadata.patch")

    # Unified diff : format légitime
    if isinstance(patch, str) and _looks_like_unified_diff(patch):
        logger.debug(
            "🔍 [REVIEWER] Using metadata.patch (unified diff, length=%d)",
            len(patch),
        )
        return patch

    # String JSON : parser
    if isinstance(patch, str):
        try:
            deserialized = json.loads(patch)
            logger.debug("🔍 [REVIEWER] Deserialized patch from JSON string")
            metadata["patch"] = deserialized
            patch = deserialized
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning(
                "⚠️ [REVIEWER] Could not deserialize patch string: %s",
                exc,
            )
            return str(patch)

    if isinstance(patch, dict):
        result = json.dumps(patch, ensure_ascii=False, default=str)
        logger.debug(
            "🔍 [REVIEWER] Using metadata.patch (length: %d)", len(result)
        )
        return result

    logger.debug("🔍 [REVIEWER] Using metadata.patch (string)")
    return str(patch)


def _fetch_patch_diff(metadata: dict[str, Any]) -> str | None:
    """Récupère le patch_diff depuis metadata."""
    patch_diff = metadata.get("patch_diff")
    if not patch_diff:
        return None
    logger.debug("🔍 [REVIEWER] SOURCE: metadata.patch_diff")
    return str(patch_diff)


def _read_file_safely(path: str) -> str | None:
    """Lit un fichier, retourne None en cas d'erreur."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("⚠️ [REVIEWER] Could not read %s: %s", path, exc)
        return None


def _fetch_last_write_file(
    metadata: dict[str, Any],
    workspace_root: str,
) -> str | None:
    """Récupère le contenu depuis metadata.last_write_file."""
    last_write = metadata.get("last_write_file")
    if not last_write or not isinstance(last_write, dict):
        return None

    path = last_write.get("path")
    if not path:
        return None

    logger.debug(
        "🔍 [REVIEWER] SOURCE: metadata.last_write_file.path=%s",
        path,
    )

    full_path = os.path.join(workspace_root, path)
    if not os.path.exists(full_path):
        return None

    content = _read_file_safely(full_path)
    if content is None:
        return None

    logger.debug(
        "🔍 [REVIEWER] Read from workspace via last_write_file: "
        "%s (length: %d)",
        path,
        len(content),
    )
    return f"File: {path}\n\nContent:\n{content}"


def fetch_from_metadata(ctx: Any) -> str | None:
    """Récupère le contenu depuis ctx.metadata.

    Ordre :
        1. metadata.patch
        2. metadata.patch_diff
        3. metadata.last_write_file.path (lecture workspace)
    """
    metadata = getattr(ctx, "metadata", None)
    if not isinstance(metadata, dict):
        return None

    content = _fetch_patch(metadata)
    if content:
        return content

    content = _fetch_patch_diff(metadata)
    if content:
        return content

    workspace_root = getattr(ctx, "workspace_root", ".")
    return _fetch_last_write_file(metadata, workspace_root)
