# chat/core/chat_modes_pkg/_normal_mode.py

"""Handler pour le mode /normal.

Chat streaming simple (pas de plan, pas d'orchestrateur).
"""

from __future__ import annotations

from typing import Any

from forgecode.chat.runtime.streaming import StreamRenderer


async def handle_normal_mode(
    user_input: str,
    renderer: Any,
    ui_state: Any,
    ctx: Any,
    model_manager: Any,
) -> str:
    """Handle /normal mode: simple streaming chat (no plan).

    Args:
        user_input: Demande de l'utilisateur.
        renderer: ChatRenderer.
        ui_state: UIState à mettre à jour.
        ctx: CLIContext.
        model_manager: ModelManager.

    Returns:
        Output du LLM (str).
    """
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


__all__ = ["handle_normal_mode"]
