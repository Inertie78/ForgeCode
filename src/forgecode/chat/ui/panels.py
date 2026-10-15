# chat/ui/panels.py

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax


# ---------------------------------------------------------------------------
# Dataclasses — EXACTEMENT celles utilisées par renderer.py
# ---------------------------------------------------------------------------

@dataclass
class ContextPanelData:
    loaded_files: List[str]
    tokens_used: int
    context_window: int


@dataclass
class MemoryPanelData:
    short_term: int
    long_term: int


@dataclass
class ToolsPanelData:
    used_tools: List[str]
    last_tool: Optional[str]


@dataclass
class ModelPanelData:
    model: str
    provider: str
    temperature: float
    max_tokens: int


@dataclass
class StatusPanelData:
    agent: str
    step: int
    mode: str
    branch: Optional[str]


@dataclass
class LogsPanelData:
    logs: List[str]
    scroll: int = 0


# ---------------------------------------------------------------------------
# NOUVEAUX PANELS : TIMELINE + PATCH DIFF
# ---------------------------------------------------------------------------

@dataclass
class TimelinePanelData:
    events: List[str]
    scroll: int = 0


@dataclass
class PatchPanelData:
    diff: str
    scroll: int = 0


# ---------------------------------------------------------------------------
# PANELS EXISTANTS
# ---------------------------------------------------------------------------

def build_context_panel(data: ContextPanelData) -> Panel:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Files:", str(len(data.loaded_files)))
    table.add_row("Tokens:", str(data.tokens_used))
    table.add_row("Window:", str(data.context_window))
    table.add_row("Loaded:", ", ".join(data.loaded_files)[:25] or "-")
    return Panel(table, title="Context", border_style="cyan")


def build_memory_panel(data: MemoryPanelData) -> Panel:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Short:", str(data.short_term))
    table.add_row("Long:", str(data.long_term))
    return Panel(table, title="Memory", border_style="magenta")


def build_tools_panel(data: ToolsPanelData) -> Panel:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Used:", str(len(data.used_tools)))
    table.add_row("Last:", data.last_tool or "-")
    table.add_row("List:", ", ".join(data.used_tools)[:25] or "-")
    return Panel(table, title="Tools", border_style="yellow")


def build_model_panel(data: ModelPanelData) -> Panel:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Model:", data.model)
    table.add_row("Prov:", data.provider)
    table.add_row("Temp:", str(data.temperature))
    table.add_row("MaxTok:", str(data.max_tokens))
    return Panel(table, title="Model", border_style="green")


def build_status_panel(data: StatusPanelData) -> Panel:
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_row("Agent:", data.agent)
    table.add_row("Step:", str(data.step))
    table.add_row("Mode:", data.mode)
    table.add_row("Branch:", data.branch or "-")
    return Panel(table, title="Status", border_style="blue")


# ---------------------------------------------------------------------------
# LOGS PANEL — AVEC SCROLL
# ---------------------------------------------------------------------------

def build_logs_panel(logs: LogsPanelData):
    lines = logs.logs or []
    scroll = logs.scroll

    max_visible = 5

    total = len(lines)
    max_scroll = max(0, total - max_visible)

    scroll = max(0, min(scroll, max_scroll))

    start = total - scroll - max_visible
    start = max(0, start)
    end = start + max_visible

    visible = lines[start:end]

    return "\n".join(visible)


# ---------------------------------------------------------------------------
# NOUVEAU : TIMELINE PANEL
# ---------------------------------------------------------------------------

def build_timeline_panel(data: TimelinePanelData) -> Panel:
    events = data.events or []
    scroll = data.scroll

    max_visible = 10
    total = len(events)
    max_scroll = max(0, total - max_visible)

    scroll = max(0, min(scroll, max_scroll))

    start = total - scroll - max_visible
    start = max(0, start)
    end = start + max_visible

    visible = events[start:end]

    content = "\n".join(visible) if visible else "(no events)"

    return Panel(
        content,
        title=f"Agent Timeline ({total} events)",
        border_style="bright_blue",
        padding=(1, 1),
    )


# ---------------------------------------------------------------------------
# NOUVEAU : PATCH DIFF PANEL
# ---------------------------------------------------------------------------

def build_patch_panel(data: PatchPanelData) -> Panel:
    diff = data.diff or "(no diff)"
    syntax = Syntax(diff, "diff", theme="ansi_dark", line_numbers=False)

    return Panel(
        syntax,
        title="Patch Diff",
        border_style="bright_green",
        padding=(1, 1),
    )
