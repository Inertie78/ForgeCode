# agents/orchestrator/tool_registry/loader.py

"""Chargement des tools depuis le CATALOG."""
from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .catalog import CATALOG
from .registration import register_tool

logger = LoggerManager.get_logger(__name__)


def load_all(registry: Any) -> None:
    """Charge tous les tools du CATALOG dans le registry."""
    logger.debug("🔍 [ToolRegistry] Loading tools...")

    for category, factories in CATALOG.items():
        _load_category(registry, category, factories)

    # INFO : résumé utile (1 ligne par init d'orchestrateur).
    logger.info("🔍 [ToolRegistry] Loaded %d tools", len(registry.tools))


def _load_category(registry: Any, category: str, factories: tuple) -> None:
    loaded = 0
    for factory in factories:
        try:
            tool = factory(registry.llm)
            register_tool(registry, tool)
            loaded += 1
        except Exception as exc:
            # ERROR : on garde, car c'est un vrai échec de chargement.
            logger.error(
                "🚨 [ToolRegistry] %s tool failed to load: %s", category, exc
            )

    if loaded > 0:
        # DEBUG : trop verbeux en INFO (8 catégories × ~40 inits).
        logger.debug(
            "🔍 [ToolRegistry] %s tools loaded", category.capitalize()
        )
