# agents/orchestrator/executor/step/analysis.py

"""Stockage du contenu analysis dans les métadonnées.

Responsabilité :
    - _handle_analysis_metadata : extraire step["content"] et le stocker
      dans metadata["analysis"]["step_content"] pour les steps analysis.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import STEP_TYPE_ANALYSIS

logger = LoggerManager.get_logger(__name__)


def _handle_analysis_metadata(
    step_type: str,
    step: dict[str, Any],
    ctx: Any,
) -> None:
    """Stocke le contenu du step analysis dans les métadonnées."""
    if step_type != STEP_TYPE_ANALYSIS:
        return

    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return

    logger.info(
        "🔍 [EXECUTOR] ANALYSIS step detected - "
        "will store step_content in metadata"
    )

    analysis_metadata = metadata.setdefault("analysis", {})

    if not isinstance(analysis_metadata, dict):
        analysis_metadata = {}
        metadata["analysis"] = analysis_metadata

    content = step.get("content")
    analysis_metadata["step_content"] = content

    preview = str(content or "MISSING")[:100]
    logger.info(
        "🔍 [EXECUTOR] analysis.step_content = %s",
        preview,
    )


__all__ = [
    "_handle_analysis_metadata",
]
