# chat/ui/state_factory/_model.py

"""Model panel helpers."""

from __future__ import annotations

from typing import Any

from forgecode.chat.ui.panels import ModelPanelData
from forgecode.chat.ui.state import UIState

# Note: `_safe_get` uses getattr(), which does NOT work on dicts.
# `entry` here is a dict (from ModelManager.get_current_entry()),
# so we must use `entry.get()` for its keys, and `getattr()` only
# for the config object (LLMConfig-like).


def _get_model_name(model_manager: Any) -> str:
    """Return the current model name via the public API."""
    if model_manager is None:
        return "unknown"
    try:
        name = model_manager.get_current()
        return str(name) if name else "unknown"
    except Exception:
        return "unknown"


def _get_model_entry(model_manager: Any) -> dict[str, Any]:
    """Return the current model entry via the public API."""
    if model_manager is None:
        return {}
    try:
        entry = model_manager.get_current_entry()
        return entry if isinstance(entry, dict) else {}
    except Exception:
        return {}


def _build_model_panel(model_manager: Any) -> ModelPanelData:
    """Build a ModelPanelData from the current model entry.

    Args:
        model_manager: ModelManager (or None).

    Returns:
        ModelPanelData with model/provider/temperature/max_tokens.
    """
    model_name = _get_model_name(model_manager)
    entry = _get_model_entry(model_manager)

    if not entry:
        return ModelPanelData(
            model=model_name,
            provider="unknown",
            temperature=0,
            max_tokens=0,
        )

    # entry is a dict → use .get(), not getattr()/_safe_get()
    cfg = entry.get("config")
    if cfg is None:
        return ModelPanelData(
            model=model_name,
            provider=str(entry.get("backend", "unknown")),
            temperature=0,
            max_tokens=0,
        )

    # cfg is an object (LLMConfig) → getattr() works
    return ModelPanelData(
        model=model_name,
        provider=str(entry.get("backend", "unknown")),
        temperature=getattr(cfg, "temperature", 0),
        max_tokens=getattr(cfg, "max_tokens", 0),
    )


def refresh_model_panel(ui_state: UIState, model_manager: Any) -> None:
    """Refresh the model panel from the current model entry.

    Args:
        ui_state: UIState to update.
        model_manager: ModelManager (or None).
    """
    ui_state.model = _build_model_panel(model_manager)
