# chat/ui/state.py

from __future__ import annotations

from dataclasses import dataclass, field

from .panels import (
    ContextPanelData,
    MemoryPanelData,
    ModelPanelData,
    StatusPanelData,
    ToolsPanelData,
    LogsPanelData,
    TimelinePanelData,
    PatchPanelData,
)


@dataclass
class UIState:
    context: ContextPanelData
    memory: MemoryPanelData
    tools: ToolsPanelData
    model: ModelPanelData
    status: StatusPanelData
    logs: LogsPanelData

    timeline: TimelinePanelData = field(
        default_factory=lambda: TimelinePanelData(events=[])
    )

    patch: PatchPanelData = field(
        default_factory=lambda: PatchPanelData(diff="")
    )
