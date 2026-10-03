# agents/orchestrator/patch_pipeline/tools_provider.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from . import meta as meta_utils
from .constants import APPLY_TOOL_NAME, GENERATE_TOOL_NAME

logger = LoggerManager.get_logger(__name__)


def get_tools(
    tools: dict[str, Any],
    meta: dict[str, Any],
) -> tuple[Any | None, Any | None]:
    """
    Récupère les deux tools obligatoires du pipeline.

    Retourne (gen_tool, apply_tool). Les deux sont None si l'un manque.
    """
    gen_tool = tools.get(GENERATE_TOOL_NAME)
    apply_tool = tools.get(APPLY_TOOL_NAME)

    missing = False

    if gen_tool is None:
        logger.error(
            "🚨 [PatchPipeline] Missing tool: %s",
            GENERATE_TOOL_NAME,
        )
        meta_utils.record(
            meta,
            f"Missing tool: {GENERATE_TOOL_NAME}",
        )
        missing = True

    if apply_tool is None:
        logger.error(
            "🚨 [PatchPipeline] Missing tool: %s",
            APPLY_TOOL_NAME,
        )
        meta_utils.record(
            meta,
            f"Missing tool: {APPLY_TOOL_NAME}",
        )
        missing = True

    if missing:
        return None, None

    return gen_tool, apply_tool
