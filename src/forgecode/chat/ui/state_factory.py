# chat/ui/state_factory.py

from __future__ import annotations

import subprocess
from pathlib import Path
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

def _safe_get(obj: Any, attr: str, default: Any = None) -> Any:
    """getattr sécurisé."""
    if obj is None:
        return default
    return getattr(obj, attr, default)

def _extract_snippet(kind: str, data: dict[str, Any]) -> str:
    """Extrait un snippet lisible depuis un event (legacy + bus)."""
    extractors: dict[str, Callable[[dict[str, Any]], str]] = {
        "thought": lambda d: str(d.get("thought", "")).strip(),
        "action": lambda d: str(d.get("action", "")).strip(),
        "observation": lambda d: str(d.get("result", "")).strip(),
        "tool_result": lambda d: f"{d.get('tool')} -> {str(d.get('result'))[:60]}",
        "patch": lambda d: "(patch diff)",
        "final_answer": lambda d: str(d.get("answer", "")).strip(),
        "step_started": lambda d: f"{d.get('step_type', '?')} -> {d.get('tool', '-')}",
        "step_completed": lambda d: f"{d.get('step_type', '?')} OK",
        "step_failed": lambda d: (
            f"{d.get('step_type', '?')} FAILED: "
            f"{str(d.get('error', ''))[:60]}"
        ),
        "tool_invoked": lambda d: str(d.get("tool", "")).strip(),
        "patch_applied": lambda d: f"{d.get('step_type', '?')} applied",
        "review_rejected": lambda d: "rejected -> debugger",
        "test_failed": lambda d: "tests failed -> debugger",
        "plan_started": lambda d: f"{d.get('count', '?')} steps",
        "plan_completed": lambda d: str(d.get("reason", "done")),
        "plan_failed": lambda d: f"FAILED: {str(d.get('error', ''))[:60]}",
    }
    extractor = extractors.get(kind)
    if extractor is None:
        return ""
    try:
        return extractor(data)
    except Exception:
        return ""

# ---------------------------------------------------------------------------
# GIT BRANCH HELPER
# ---------------------------------------------------------------------------

def _get_git_branch(workspace_root: str | None) -> str | None:
    """
    Retourne la branche git courante du workspace.

    Utilise `git rev-parse --abbrev-ref HEAD` via subprocess avec timeout
    court. Ne lève jamais d'exception.

    Note sécurité : `git rev-parse` est appelé une fois par refresh UI,
    pas en boucle, et ne touche pas CUDA. Pas de risque de race avec
    llama_cpp (contrairement au SIGSEGV nvidia-smi corrigé précédemment).

    Retourne None si :
        - workspace_root absent
        - pas un repo git
        - git non installé
        - timeout (> 1s)
        - erreur quelconque

    Fallback : lit `.git/HEAD` directement si subprocess échoue
    (worktrees, permissions, git absent).
    """
    if not workspace_root:
        return None

    root = str(workspace_root)

    # Essai 1 : subprocess git rev-parse (robuste, gère worktrees)
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            stderr=subprocess.DEVNULL,
            timeout=1.0,
            text=True,
        )
        branch = out.strip()
        if branch and branch != "HEAD":  # HEAD = detached state
            return branch
    except (subprocess.SubprocessError, OSError, FileNotFoundError):
        pass

    # Essai 2 : lecture directe .git/HEAD (pas de subprocess)
    try:
        head = Path(root) / ".git" / "HEAD"
        if head.is_file():
            content = head.read_text().strip()
            if content.startswith("ref: refs/heads/"):
                return content.removeprefix("ref: refs/heads/")
            # detached HEAD → SHA court
            return content[:7] if content else None
    except Exception:  # noqa: BLE001
        pass

    return None


# ---------------------------------------------------------------------------
# MODEL HELPERS
# ---------------------------------------------------------------------------

def _get_model_name(model_manager: Any) -> str:
    """Retourne le nom du modèle courant via l'API publique."""
    if model_manager is None:
        return "unknown"
    try:
        name = model_manager.get_current()
        return str(name) if name else "unknown"
    except Exception:
        return "unknown"


def _get_model_entry(model_manager: Any) -> dict[str, Any]:
    """Retourne l'entrée du modèle courant via l'API publique."""
    if model_manager is None:
        return {}
    try:
        entry = model_manager.get_current_entry()
        return entry if isinstance(entry, dict) else {}
    except Exception:
        return {}


def _build_model_panel(model_manager: Any) -> ModelPanelData:
    model_name = _get_model_name(model_manager)
    entry = _get_model_entry(model_manager)

    if not entry:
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
        provider=str(entry.get("backend", "unknown")),
        temperature=getattr(cfg, "temperature", 0),
        max_tokens=getattr(cfg, "max_tokens", 0),
    )


# ---------------------------------------------------------------------------
# BUILD INITIAL UI STATE
# ---------------------------------------------------------------------------

def build_ui_state(model_manager: Any) -> UIState:
    settings = get_settings()
    return UIState(
        context=ContextPanelData(
            loaded_files=[], tokens_used=0,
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


# ---------------------------------------------------------------------------
# MODEL PANEL
# ---------------------------------------------------------------------------

def refresh_model_panel(ui_state: UIState, model_manager: Any) -> None:
    ui_state.model = _build_model_panel(model_manager)


# ---------------------------------------------------------------------------
# MEMORY + TIMELINE
# ---------------------------------------------------------------------------

def refresh_memory_and_timeline(
    ui_state: UIState,
    events: list[dict[str, Any]],
) -> None:
    """Met à jour Memory (short/long) + Timeline."""
    current_short = len(events)
    prev_long = getattr(ui_state.memory, "long_term", 0) or 0
    new_long = max(prev_long, current_short)

    ui_state.memory = MemoryPanelData(
        short_term=current_short,
        long_term=new_long,
    )

    formatted: list[str] = []
    for idx, event in enumerate(events, start=1):
        agent = str(event.get("agent", "?"))
        kind = str(event.get("kind", "?"))

        raw_data = event.get("data", {})
        data = raw_data if isinstance(raw_data, dict) else {}

        seq = event.get("sequence")
        step = data.get("step")

        if seq is not None:
            label = f"[{idx}] {agent} :: {kind} (#{seq})"
        elif step is not None:
            label = f"[{idx}] step {step} :: {agent} :: {kind}"
        else:
            label = f"[{idx}] {agent} :: {kind}"

        snippet = _extract_snippet(kind, data)
        if snippet:
            label += f" | {snippet[:80]}"

        formatted.append(label)

    ui_state.timeline = TimelinePanelData(events=formatted, scroll=0)


# ---------------------------------------------------------------------------
# CONTEXT PANEL
# ---------------------------------------------------------------------------

def _context_from_session_stats(cm: Any) -> tuple[list[str], int] | None:
    """Extrait (files, tokens) depuis ContextManager session stats."""
    get_stats = _safe_get(cm, "get_session_stats")
    if callable(get_stats):
        try:
            stats = get_stats()
            if isinstance(stats, dict):
                return (
                    list(stats.get("files") or []),
                    int(stats.get("tokens") or 0),
                )
        except Exception:
            pass

    files_attr = _safe_get(cm, "session_files")
    tokens_attr = _safe_get(cm, "session_tokens")
    if files_attr is not None or tokens_attr is not None:
        return (list(files_attr or []), int(tokens_attr or 0))
    return None


def _context_from_bus(orch: Any) -> tuple[list[str], int]:
    """Extrait (files, tokens) depuis le bus (fallback)."""
    bus = _safe_get(orch, "event_bus")
    if bus is None:
        return ([], 0)

    import re as _re
    paths_set: set[str] = set()
    for event in bus.history():
        kind = event.kind.value if hasattr(event, "kind") else ""
        if kind not in ("step_completed", "patch_applied"):
            continue
        data = getattr(event, "data", {}) or {}
        preview = str(data.get("result_preview", ""))
        for m in _re.finditer(r'"path"\s*:\s*"([^"]+)"', preview):
            paths_set.add(m.group(1))
    files = sorted(paths_set)
    return (files, len(files) * 100)


def refresh_context_panel(ui_state: UIState, ctx: Any) -> None:
    """Rafraîchit le panneau Context."""
    orch = _safe_get(ctx, "orchestrator")
    components = _safe_get(orch, "components")
    cm = _safe_get(ctx, "context_manager") or _safe_get(components, "context_manager")

    loaded_files: list[str] = []
    tokens_used = 0

    if cm is not None:
        result = _context_from_session_stats(cm)
        if result is not None:
            loaded_files, tokens_used = result

    if not loaded_files:
        loaded_files, tokens_used = _context_from_bus(orch)

    ui_state.context = ContextPanelData(
        loaded_files=loaded_files,
        tokens_used=tokens_used,
        context_window=get_settings().context_window,
    )

# ---------------------------------------------------------------------------
# TOOLS PANEL
# ---------------------------------------------------------------------------

def _tool_from_event(event: dict[str, Any]) -> str | None:
    """Extrait le tool d'un event (selon le kind)."""
    kind = event.get("kind")
    data = event.get("data", {})
    if not isinstance(data, dict):
        return None

    if kind in ("tool_invoked", "tool_result"):
        tool = data.get("tool")
        return str(tool) if tool else None

    if kind == "step_started":
        tool = data.get("tool")
        if tool and tool != "-":
            return str(tool)

    return None

def refresh_tools_panel(ui_state: UIState, events: list[dict[str, Any]]) -> None:
    """Met à jour le panneau Tools depuis les events."""
    tools: list[str] = []
    for event in events:
        tool = _tool_from_event(event)
        if tool:
            tools.append(tool)

    unique_tools = list(dict.fromkeys(tools))
    ui_state.tools = ToolsPanelData(
        used_tools=unique_tools,
        last_tool=unique_tools[-1] if unique_tools else None,
    )

# ---------------------------------------------------------------------------
# STATUS PANEL — dérivé du bus + git branch
# ---------------------------------------------------------------------------

def _status_from_execution_context(execution_context: Any, branch: str | None) -> StatusPanelData:
    """Construit StatusPanelData depuis execution_context."""
    agent = _safe_get(execution_context, "current_agent", "Unknown")
    step = _safe_get(execution_context, "step", 0)
    mode = _safe_get(execution_context, "mode", "interactive")
    return StatusPanelData(
        agent=str(agent) if agent is not None else "Unknown",
        step=int(step) if step is not None else 0,
        mode=str(mode) if mode is not None else "interactive",
        branch=branch,
    )


def _status_from_bus(bus: Any, branch: str | None) -> StatusPanelData:
    """Construit StatusPanelData depuis le bus."""
    events = bus.history()
    step = sum(1 for e in events if e.kind.value == "step_started")

    agent = "MainAgent"
    for e in reversed(events):
        if e.kind.value in (
            "step_started", "plan_started",
            "review_started", "patch_applied",
        ):
            agent = e.agent
            break

    mode = "auto" if any(e.kind.value == "plan_started" for e in events) else "interactive"

    return StatusPanelData(agent=agent, step=step, mode=mode, branch=branch)


def refresh_status_panel(ui_state: UIState, ctx: Any) -> None:
    """Rafraîchit Status depuis le bus + git branch."""
    orch = _safe_get(ctx, "orchestrator")
    bus = _safe_get(orch, "event_bus")
    workspace_root = _safe_get(ctx, "workspace_root")
    branch = _get_git_branch(workspace_root)

    execution_context = _safe_get(orch, "execution_context")
    if execution_context is not None:
        ui_state.status = _status_from_execution_context(execution_context, branch)
        return

    if bus is None:
        ui_state.status = StatusPanelData(
            agent="MainAgent", step=0, mode="interactive", branch=branch,
        )
        return

    ui_state.status = _status_from_bus(bus, branch)

# ---------------------------------------------------------------------------
# PATCH PANEL
# ---------------------------------------------------------------------------

def refresh_patch_panel(ui_state: UIState, events: list[dict[str, Any]]) -> None:
    diffs: list[str] = []
    for event in events:
        kind = event.get("kind")
        raw_data = event.get("data", {})
        if not isinstance(raw_data, dict):
            continue
        if kind == "patch_applied":
            preview = raw_data.get("result_preview")
            step_type = raw_data.get("step_type", "patch")
            if preview:
                diffs.append(f"[{step_type}] {preview}")
            continue
        if kind == "patch":
            diff = raw_data.get("diff")
            if diff:
                diffs.append(str(diff))

    ui_state.patch = PatchPanelData(
        diff=diffs[-1] if diffs else "(no diff)",
    )
