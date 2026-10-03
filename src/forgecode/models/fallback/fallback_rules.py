# models/fallback/fallback_rules.py

from __future__ import annotations

from typing import List

from ..core.model_manager import ModelManager


def _filter_by_role(mm: ModelManager, role: str) -> List[str]:
    return [
        m for m in mm.list_models()
        if mm.registry.get_entry(m)["role"] == role
    ]


def _filter_by_tier(mm: ModelManager, tier: str) -> List[str]:
    return [
        m for m in mm.list_models()
        if mm.registry.get_entry(m)["tier"] == tier
    ]


def apply_fallbacks(mm: ModelManager) -> None:
    models = mm.list_models()

    if not models:
        return

    # Fallback général → général
    general = _filter_by_role(mm, "general")
    if len(general) >= 2:
        mm.set_fallback(general[0], general[1])

    # Fallback reasoning → reasoning_light
    reasoning = _filter_by_role(mm, "reasoning")
    reasoning_light = _filter_by_role(mm, "reasoning_light")
    if reasoning and reasoning_light:
        mm.set_fallback(reasoning[0], reasoning_light[0])

    # Fallback heavy → core
    heavy = _filter_by_tier(mm, "heavy")
    core = _filter_by_tier(mm, "core")
    if heavy and core:
        mm.set_fallback(heavy[0], core[0])
