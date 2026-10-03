# agents/specialized/reviewer/content_fetcher/fetcher.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .last_result_fetcher import fetch_fallback, fetch_from_last_result
from .metadata_fetcher import fetch_from_metadata

logger = LoggerManager.get_logger(__name__)


def get_review_content(ctx: Any) -> str | None:
    """
    Récupère le contenu à reviewer depuis la source de vérité.

    Stratégie (ordre de priorité) :
        1. metadata.patch (désérialisé si JSON)
        2. metadata.patch_diff
        3. metadata.last_write_file (lecture workspace)
        4. last_result (write_file / preview)
        5. last_result brut (fallback)
    """
    logger.info("🔍 [REVIEWER] _get_review_content START")

    content = fetch_from_metadata(ctx)
    if content:
        return content

    content = fetch_from_last_result(ctx)
    if content:
        return content

    content = fetch_fallback(ctx)
    if content:
        return content

    logger.warning("⚠️ [REVIEWER] NO content found from any source")
    return None
