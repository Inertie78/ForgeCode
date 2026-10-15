# chat/ui/state_factory.py

from __future__ import annotations

from typing import Any, Callable

from forgecode.chat.ui.state import UIState
from forgecode.chat.ui.panels import (
    ContextPanelData,
    MemoryPanelData,
    ModelPanelData,
    StatusPanelData,
    ToolsPanelData,
    LogsPanelData,
    TimelinePanelData,
    PatchPanelData,
)
from forgecode.core.config import get_settings


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _safe_get(
    obj: Any,
    attr: str,
    default: Any = None,
) -> Any:
    """
    getattr sécurisé.

    Retourne explicitement Any afin d'éviter que le type
    `Any | None` ne soit propagé dans toute l'UI.
    """
    if obj is None:
        return default

    return getattr(obj, attr, default)


def _extract_snippet(
    kind: str,
    data: dict[str, Any],
) -> str:
    extractors: dict[
        str,
        Callable[[dict[str, Any]], str],
    ] = {
        "thought": lambda d: str(
            d.get("thought", "")
        ).strip(),

        "action": lambda d: str(
            d.get("action", "")
        ).strip(),

        "observation": lambda d: str(
            d.get("result", "")
        ).strip(),

        "tool_result": lambda d: (
            f"{d.get('tool')} -> "
            f"{str(d.get('result'))[:60]}"
        ),

        "patch": lambda d: "(patch diff)",

        "final_answer": lambda d: str(
            d.get("answer", "")
        ).strip(),
    }

    extractor = extractors.get(kind)

    if extractor is None:
        return ""

    return extractor(data)


# ---------------------------------------------------------------------------
# MODEL HELPERS
# ---------------------------------------------------------------------------

def _get_model_name(model_manager: Any) -> str:
    model = _safe_get(
        model_manager,
        "_current",
    )

    if model is None:
        return "unknown"

    return str(model)


def _get_registry(model_manager: Any) -> dict[str, Any]:
    registry = _safe_get(
        model_manager,
        "_registry",
        {},
    )

    if not isinstance(registry, dict):
        return {}

    return registry


def _build_model_panel(model_manager: Any) -> ModelPanelData:
    model_name = _get_model_name(model_manager)
    registry = _get_registry(model_manager)

    entry = registry.get(model_name)

    if not isinstance(entry, dict):
        return ModelPanelData(
            model=model_name,
            provider="unknown",
            temperature=0,
            max_tokens=0,
        )

    cfg = entry.get("config")

    if cfg is None:
        return ModelPanelData(
            model=model_name,
            provider=str(entry.get("backend", "unknown")),
            temperature=0,
            max_tokens=0,
        )

    return ModelPanelData(
        model=model_name,
        provider=str(
            entry.get("backend", "unknown")
        ),
        temperature=getattr(
            cfg,
            "temperature",
            0,
        ),
        max_tokens=getattr(
            cfg,
            "max_tokens",
            0,
        ),
    )


# ---------------------------------------------------------------------------
# BUILD INITIAL UI STATE
# ---------------------------------------------------------------------------

def build_ui_state(model_manager: Any) -> UIState:
    settings = get_settings()

    return UIState(
        context=ContextPanelData(
            loaded_files=[],
            tokens_used=0,
            context_window=settings.context_window,
        ),

        memory=MemoryPanelData(
            short_term=0,
            long_term=0,
        ),

        tools=ToolsPanelData(
            used_tools=[],
            last_tool=None,
        ),

        model=_build_model_panel(
            model_manager
        ),

        status=StatusPanelData(
            agent="MainAgent",
            step=0,
            mode="interactive",
            branch=None,
        ),

        logs=LogsPanelData(
            logs=[],
            scroll=0,
        ),

        timeline=TimelinePanelData(
            events=[],
            scroll=0,
        ),

        patch=PatchPanelData(
            diff="",
        ),
    )


# ---------------------------------------------------------------------------
# MODEL PANEL
# ---------------------------------------------------------------------------

def refresh_model_panel(
    ui_state: UIState,
    model_manager: Any,
) -> None:
    ui_state.model = _build_model_panel(
        model_manager
    )


# ---------------------------------------------------------------------------
# MEMORY + TIMELINE PANELS
# ---------------------------------------------------------------------------

def refresh_memory_and_timeline(
    ui_state: UIState,
    events: list[dict[str, Any]],
) -> None:
    ui_state.memory = MemoryPanelData(
        short_term=len(events),
        long_term=0,
    )

    formatted: list[str] = []

    for idx, event in enumerate(
        events,
        start=1,
    ):
        agent = str(
            event.get("agent", "?")
        )

        kind = str(
            event.get("kind", "?")
        )

        raw_data = event.get(
            "data",
            {},
        )

        data = (
            raw_data
            if isinstance(raw_data, dict)
            else {}
        )

        step = data.get("step")

        base = (
            f"[{idx}] "
            f"{agent} :: "
            f"{kind}"
        )

        if step is not None:
            label = (
                f"[{idx}] "
                f"step {step} :: "
                f"{agent} :: "
                f"{kind}"
            )
        else:
            label = base

        snippet = _extract_snippet(
            kind,
            data,
        )

        if snippet:
            label += f" | {snippet[:80]}"

        formatted.append(label)

    ui_state.timeline = TimelinePanelData(
        events=formatted,
        scroll=0,
    )


# ---------------------------------------------------------------------------
# CONTEXT PANEL
# ---------------------------------------------------------------------------

def refresh_context_panel(
    ui_state: UIState,
    ctx: Any,
) -> None:
    cm = _safe_get(
        ctx,
        "context_manager",
    )

    if cm is None:
        settings = get_settings()

        ui_state.context = ContextPanelData(
            loaded_files=[],
            tokens_used=0,
            context_window=settings.context_window,
        )
        return

    loaded_files = _safe_get(
        cm,
        "loaded_files",
        [],
    )

    tokens_used = _safe_get(
        cm,
        "tokens_used",
        0,
    )

    ui_state.context = ContextPanelData(
        loaded_files=loaded_files,
        tokens_used=int(tokens_used or 0),
        context_window=get_settings().context_window,
    )


# ---------------------------------------------------------------------------
# TOOLS PANEL
# ---------------------------------------------------------------------------

def refresh_tools_panel(
    ui_state: UIState,
    events: list[dict[str, Any]],
) -> None:
    tools: list[str] = []

    for event in events:
        if event.get("kind") != "tool_result":
            continue

        data = event.get(
            "data",
            {},
        )

        if not isinstance(data, dict):
            continue

        tool = data.get("tool")

        if tool:
            tools.append(str(tool))

    ui_state.tools = ToolsPanelData(
        used_tools=tools,
        last_tool=tools[-1] if tools else None,
    )


# ---------------------------------------------------------------------------
# STATUS PANEL
# ---------------------------------------------------------------------------

def refresh_status_panel(
    ui_state: UIState,
    ctx: Any,
) -> None:
    orchestrator = _safe_get(
        ctx,
        "orchestrator",
    )

    execution_context = _safe_get(
        orchestrator,
        "execution_context",
    )

    if execution_context is None:
        ui_state.status = StatusPanelData(
            agent="MainAgent",
            step=0,
            mode="interactive",
            branch=None,
        )
        return

    agent = _safe_get(
        execution_context,
        "current_agent",
        "Unknown",
    )

    step = _safe_get(
        execution_context,
        "step",
        0,
    )

    mode = _safe_get(
        execution_context,
        "mode",
        "interactive",
    )

    branch = _safe_get(
        execution_context,
        "branch",
    )

    ui_state.status = StatusPanelData(
        agent=str(agent) if agent is not None else "Unknown",
        step=int(step) if step is not None else 0,
        mode=str(mode) if mode is not None else "interactive",
        branch=(
            str(branch)
            if branch is not None
            else None
        ),
    )


# ---------------------------------------------------------------------------
# PATCH PANEL
# ---------------------------------------------------------------------------

def refresh_patch_panel(
    ui_state: UIState,
    events: list[dict[str, Any]],
) -> None:
    diffs: list[str] = []

    for event in events:
        if event.get("kind") != "patch":
            continue

        data = event.get(
            "data",
            {},
        )

        if not isinstance(data, dict):
            continue

        diff = data.get("diff")

        if diff:
            diffs.append(str(diff))

    ui_state.patch = PatchPanelData(
        diff=(
            diffs[-1]
            if diffs
            else "(no diff)"
        ),
    )
