# agents/specialized/reviewer/content_fetcher/last_result_fetcher.py

from __future__ import annotations

import json
import os
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


def _read_file_safely(path: str) -> str | None:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("⚠️ [REVIEWER] Could not read %s: %s", path, exc)
        return None


def _fetch_written_file(
    data: dict[str, Any],
    workspace_root: str,
) -> str | None:
    """Récupère le contenu d'un fichier écrit via write_file."""
    if "File written" not in str(data.get("message", "")):
        return None

    path = data.get("path")
    if not path:
        return None

    logger.info(
        "🔍 [REVIEWER] SOURCE: last_result.write_file.path=%s",
        path,
    )

    full_path = os.path.join(workspace_root, path)
    if not os.path.exists(full_path):
        logger.warning("⚠️ [REVIEWER] File not found: %s", full_path)
        return None

    content = _read_file_safely(full_path)
    if content is None:
        return None

    logger.info(
        "🔍 [REVIEWER] Read from workspace via last_result: %s (length: %d)",
        path,
        len(content),
    )
    return f"File: {path}\n\nContent:\n{content}"


def _fetch_preview(data: dict[str, Any]) -> str | None:
    """Récupère le contenu depuis data['preview']."""
    preview = data.get("preview")
    if not preview:
        return None

    logger.info("🔍 [REVIEWER] SOURCE: last_result.preview")
    path = data.get("path", "unknown")
    return f"File: {path}\n\nPreview:\n{preview}"


def fetch_from_last_result(ctx: Any) -> str | None:
    """
    Récupère le contenu depuis ctx.last_result.

    Cas gérés :
        1. write_file avec 'File written' → lecture du fichier
        2. Présence de 'preview' → utilisation directe
    """
    last_result = getattr(ctx, "last_result", "")
    if not isinstance(last_result, str):
        return None

    logger.info(
        "🔍 [REVIEWER] last_result type: str, length: %d",
        len(last_result),
    )

    try:
        data = json.loads(last_result)
    except (json.JSONDecodeError, TypeError) as exc:
        logger.warning("⚠️ [REVIEWER] Could not parse last_result: %s", exc)
        return None

    if not isinstance(data, dict) or data.get("success") is not True:
        return None

    workspace_root = getattr(ctx, "workspace_root", ".")

    content = _fetch_written_file(data, workspace_root)
    if content:
        return content

    return _fetch_preview(data)


def fetch_fallback(ctx: Any) -> str | None:
    """
    Dernier recours : retourne last_result brut (string ou JSON).
    """
    last_result = getattr(ctx, "last_result", "")
    if not last_result:
        return None

    logger.info("🔍 [REVIEWER] SOURCE: last_result (fallback)")

    if isinstance(last_result, dict):
        return json.dumps(last_result, ensure_ascii=False, default=str)

    return str(last_result)
