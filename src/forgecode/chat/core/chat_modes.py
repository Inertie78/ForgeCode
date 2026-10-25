# chat/core/chat_modes.py

from __future__ import annotations

import re
from typing import Any

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.chat.runtime.streaming import StreamRenderer


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

# Fallback regex pour extraire "path" d'un result_preview (legacy events)
_PATH_IN_PREVIEW = re.compile(r'"path"\s*:\s*"([^"]+)"')

# Step types qui produisent une modification de fichier
_EDIT_STEP_TYPES = frozenset({
    "edit",
    "write_file",
    "generate_patch_from_instructions",
})

# Step types qui n'utilisent pas de tool
_CONTROL_STEP_TYPES = frozenset({
    "review",
    "finish",
})


# ---------------------------------------------------------------------------
# HELPERS — EXTRACTION DES MÉTADONNÉES
# ---------------------------------------------------------------------------

def _extract_files_from_events(events: list[Any]) -> list[str]:
    """
    Extrait la liste des fichiers modifiés depuis les events.

    Priorité 1 : `data.path` explicite (nouveau format logger.py)
    Priorité 2 : regex sur `data.result_preview` (legacy)
    """
    files: list[str] = []
    for e in events:
        if e.kind.value != "patch_applied":
            continue

        data = e.data or {}

        # Priorité 1 : path explicite
        path = data.get("path")
        if path:
            p = str(path)
            if p not in files:
                files.append(p)
            continue

        # Priorité 2 : fallback regex sur le preview
        preview = str(data.get("result_preview", ""))
        for m in _PATH_IN_PREVIEW.finditer(preview):
            p = m.group(1)
            if p not in files:
                files.append(p)

    return files

def _extract_tools_from_tool_invoked(events: list[Any]) -> list[str]:
    """Extrait les tools depuis les events tool_invoked."""
    tools: list[str] = []
    for e in events:
        if e.kind.value != "tool_invoked":
            continue
        tool = (e.data or {}).get("tool")
        if tool and tool not in tools:
            tools.append(str(tool))
    return tools

def _extract_tools_from_step_started(events: list[Any]) -> list[str]:
    """Extrait les tools depuis les events step_started (fallback)."""
    tools: list[str] = []
    for e in events:
        if e.kind.value != "step_started":
            continue
        tool = (e.data or {}).get("tool")
        if tool and tool != "-" and tool not in tools:
            tools.append(str(tool))
    return tools

def _extract_tools_from_events(events: list[Any]) -> list[str]:
    """
    Extrait la liste des tools utilisés depuis les events.

    Priorité 1 : `tool_invoked` events (émis par logger.log_step)
    Priorité 2 : `step_started` events avec `data.tool != "-"`
    """
    tools = _extract_tools_from_tool_invoked(events)
    if not tools:
        tools = _extract_tools_from_step_started(events)
    return tools

def _extract_review_verdict(
    events: list[Any],
    step_count: int,
    step_failed: int,
) -> str | None:
    """
    Extrait le verdict de review.

    Priorité :
        1. event review_completed avec data.verdict
        2. event review_rejected
        3. fallback : approved si 0 échec, failed sinon
    """
    # 1. review_completed avec verdict explicite
    for e in events:
        if e.kind.value == "review_completed":
            verdict = (e.data or {}).get("verdict")
            if verdict is not None:
                return str(verdict)

    # 2. review_rejected
    for e in events:
        if e.kind.value == "review_rejected":
            return "rejected"

    # 3. fallback
    if step_count > 0:
        return "approved" if step_failed == 0 else "failed"

    return None

def _find_first_error(events: list[Any], kind: str) -> str | None:
    """Retourne le premier `error` d'un event du kind donné."""
    for e in events:
        if e.kind.value != kind:
            continue
        err = (e.data or {}).get("error")
        if err:
            return str(err)
    return None

def _extract_failure_details(
    events: list[Any],
) -> tuple[str | None, bool]:
    """
    Extrait les détails d'échec.

    Returns:
        (error_message_or_None, rollback_done_bool)
    """
    error_msg = _find_first_error(events, "step_failed")
    if error_msg is None:
        error_msg = _find_first_error(events, "plan_failed")

    rollback_done = any(e.kind.value == "rollback" for e in events)

    return error_msg, rollback_done

# ---------------------------------------------------------------------------
# RÉSUMÉ DE PLAN
# ---------------------------------------------------------------------------

def _count_steps(plan_events: list[Any]) -> tuple[int, int]:
    """Retourne (step_count, step_failed)."""
    step_count = sum(1 for e in plan_events if e.kind.value == "step_started")
    step_failed = sum(1 for e in plan_events if e.kind.value == "step_failed")
    return step_count, step_failed


def _build_summary_lines(
    header: str,
    files: list[str],
    tools: list[str],
    review_verdict: str | None,
    error_msg: str | None,
    rollback_done: bool,
    has_failure: bool,
) -> list[str]:
    """Construit les lignes du résumé (header + métadonnées)."""
    lines = [header]
    if files:
        lines.append(f"   Fichiers modifiés : {', '.join(files)}")
    if tools:
        lines.append(f"   Tools utilisés   : {', '.join(tools)}")
    if review_verdict:
        lines.append(f"   Review           : {review_verdict}")
    if has_failure:
        if error_msg:
            lines.append(f"   Échec            : {error_msg[:120]}")
        if rollback_done:
            lines.append("   Rollback         : effectué")
    return lines


# chat/core/chat_modes.py — helpers

def _get_plan_events(events: list[Any]) -> list[Any]:
    """
    Retourne les events du dernier plan (ou tous si aucun plan_started).
    """
    last_plan_idx = -1
    for idx, e in enumerate(events):
        if e.kind.value == "plan_started":
            last_plan_idx = idx
    return events[last_plan_idx:] if last_plan_idx >= 0 else events


def _summarize_plan_result(ctx: Any, user_input: str, text: str) -> str:
    """..."""
    orch = getattr(ctx, "orchestrator", None)
    bus = getattr(orch, "event_bus", None)

    if bus is None:
        return text

    events = bus.history()
    if not events:
        return text

    plan_events = _get_plan_events(events)
    if not plan_events:
        return text

    # Comptage
    step_count, step_failed = _count_steps(plan_events)

    # Métadonnées
    files = _extract_files_from_events(plan_events)
    tools = _extract_tools_from_events(plan_events)
    review_verdict = _extract_review_verdict(plan_events, step_count, step_failed)
    error_msg, rollback_done = _extract_failure_details(plan_events)
    plan_failed = any(e.kind.value == "plan_failed" for e in plan_events)
    has_failure = plan_failed or step_failed > 0

    # Header
    if has_failure:
        header = f"⚠️ Plan échoué ({step_failed}/{step_count} étape(s) en échec)"
    else:
        header = f"✅ Plan exécuté en {step_count} étape(s)"

    lines = _build_summary_lines(
        header, files, tools, review_verdict,
        error_msg, rollback_done, has_failure,
    )
    return "\n".join(lines)

# ---------------------------------------------------------------------------
# EXTRACTION LEGACY (fallback si pas de bus)
# ---------------------------------------------------------------------------

def _extract_legacy_sections(text: str, ui_state: Any) -> None:
    """
    Extrait Timeline/Tools/Patch du texte brut (format legacy).

    Kept for backward compat with orchestrators that still emit
    [Timeline]/[Tools Used]/[Patch Diff] sections.
    """
    if "[Timeline]" in text:
        timeline_section = text.split("[Timeline]", 1)[1].split("---", 1)[0]
        ui_state.timeline.events = [
            line.strip()
            for line in timeline_section.splitlines()
            if line.strip()
        ]

    if "[Tools Used]" in text:
        tools_section = text.split("[Tools Used]", 1)[1].split("---", 1)[0]
        tools_list = [
            tool.strip()
            for tool in tools_section.split(",")
            if tool.strip()
        ]
        ui_state.tools.used_tools = tools_list
        if tools_list:
            ui_state.tools.last_tool = tools_list[-1]

    if "[Patch Diff]" in text:
        diff_section = text.split("[Patch Diff]", 1)[1]
        ui_state.patch.diff = diff_section.strip()


# ---------------------------------------------------------------------------
# AUTO MODE
# ---------------------------------------------------------------------------

async def handle_auto_mode(user_input, renderer, ui_state, ctx, model_manager):
    """Handle /auto mode: run the orchestrator and update UI."""

    # Réutiliser l'orchestrateur partagé du contexte (créé dans chat_loop).
    # Fallback : en construire un si absent (tests, appels isolés).
    orchestrator = getattr(ctx, "orchestrator", None)
    if orchestrator is None:
        model_name = model_manager.get_current()
        if model_name is None:
            raise RuntimeError(
                "Aucun modèle courant configuré — vérifie config/models.json"
            )
        model = model_manager.get(model_name)

        memory = getattr(ctx, "memory", None)
        if memory is None:
            from forgecode.memory.manager import MemoryManager
            memory = MemoryManager().get_memory()

        orchestrator = AgentOrchestrator(
            llm=model,
            memory=memory,
            workspace_root=ctx.workspace_root,
            min_score=80,
            model_manager=model_manager,
        )

    ui_state.status.mode = "auto"
    ui_state.status.agent = "Orchestrator"
    ui_state.status.step += 1

    result = await orchestrator.handle(user_input)

    text = result if isinstance(result, str) else str(result)

    # Extraction legacy (au cas où le résultat contient encore des sections)
    _extract_legacy_sections(text, ui_state)

    # Résumé enrichi (au lieu du texte brut "Done.")
    summary = _summarize_plan_result(ctx, user_input, text)

    renderer.messages.append(("assistant", summary))
    renderer.chat_scroll = 0


# ---------------------------------------------------------------------------
# NORMAL MODE (inchangé)
# ---------------------------------------------------------------------------

async def handle_normal_mode(
    user_input,
    renderer,
    ui_state,
    ctx,
    model_manager,
):
    stream_renderer = StreamRenderer(renderer)

    model_name = model_manager.get_current()
    if model_name is None:
        raise RuntimeError(
            "Aucun modèle courant configuré — vérifie config/models.json"
        )
    model = model_manager.get(model_name)

    req = model.build_request(
        system_prompt="Tu es ForgeCode, un assistant de développement.",
        messages=[{"role": "user", "content": user_input}],
        tools=None,
        tool_choice=None,
    )

    output = await stream_renderer.render_stream(
        model.stream_completion(req)
    )

    stats = model.get_stats()

    ui_state.context.tokens_used = stats["total_tokens"]
    ui_state.context.context_window = stats["context_window"]

    ui_state.memory.short_term = stats["completion_tokens"]
    ui_state.memory.long_term += stats["completion_tokens"]

    return output
