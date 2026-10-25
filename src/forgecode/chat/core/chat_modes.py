# chat/core/chat_modes.py

from __future__ import annotations

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.chat.runtime.streaming import StreamRenderer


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

    # Extract timeline/tools/diff from result if present
    if "[Timeline]" in text:
        timeline_section = (
            text.split("[Timeline]", 1)[1].split("---", 1)[0]
        )
        ui_state.timeline.events = [
            line.strip()
            for line in timeline_section.splitlines()
            if line.strip()
        ]

    if "[Tools Used]" in text:
        tools_section = (
            text.split("[Tools Used]", 1)[1].split("---", 1)[0]
        )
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

    renderer.messages.append(("assistant", text))
    renderer.chat_scroll = 0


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
