# chat/ui/state_factory/_build.py

"""Build the initial UIState."""

from __future__ import annotations

from typing import Any

from forgecode.chat.ui.panels import (
    ContextPanelData,
    LogsPanelData,
    MemoryPanelData,
    PatchPanelData,
    StatusPanelData,
    TimelinePanelData,
    ToolsPanelData,
)
from forgecode.chat.ui.state import UIState
from forgecode.core.config import get_settings

from ._model import _build_model_panel


def build_ui_state(model_manager: Any) -> UIState:
    """Build the initial UIState.

    Args:
        model_manager: ModelManager (or None).

    Returns:
        A fully initialized UIState.
    """
    settings = get_settings()
    return UIState(
        context=ContextPanelData(
            loaded_files=[],
            tokens_used=0,
            context_window=settings.context_window,
        ),
        memory=MemoryPanelData(short_term=0, long_term=0),
        tools=ToolsPanelData(used_tools=[], last_tool=None),
        model=_build_model_panel(model_manager),
        status=StatusPanelData(
            agent="MainAgent",
            step=0,
            mode="interactive",
            branch=None,
        ),
        logs=LogsPanelData(logs=[], scroll=0),
        timeline=TimelinePanelData(events=[], scroll=0),
        patch=PatchPanelData(diff=""),
    )
