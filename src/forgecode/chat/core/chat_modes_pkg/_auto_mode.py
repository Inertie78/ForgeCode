# chat/core/chat_modes_pkg/_auto_mode.py

"""Handler pour le mode /auto.

Délègue à l'orchestrateur (planner flow) et construit un résumé
structuré du plan exécuté à partir de l'``AgentEventBus``.
"""

from __future__ import annotations

from typing import Any

from forgecode.agents.orchestrator.base import AgentOrchestrator

from ._legacy_extraction import extract_legacy_sections
from ._summary_builder import summarize_plan_result


async def handle_auto_mode(
    user_input: str,
    renderer: Any,
    ui_state: Any,
    ctx: Any,
    model_manager: Any,
) -> None:
    """Handle /auto mode: run the orchestrator and update UI.

    Args:
        user_input: Demande de l'utilisateur.
        renderer: ChatRenderer.
        ui_state: UIState à mettre à jour.
        ctx: CLIContext.
        model_manager: ModelManager.
    """
    orchestrator = _get_or_create_orchestrator(
        ctx, model_manager,
    )

    ui_state.status.mode = "auto"
    ui_state.status.agent = "Orchestrator"
    ui_state.status.step += 1

    result = await orchestrator.handle(user_input)

    text = result if isinstance(result, str) else str(result)

    extract_legacy_sections(text, ui_state)

    # Résumé enrichi — passer l'orchestrateur UTILISÉ
    summary = summarize_plan_result(
        ctx, user_input, text, orchestrator=orchestrator,
    )

    renderer.messages.append(("assistant", summary))
    renderer.chat_scroll = 0


def _get_or_create_orchestrator(
    ctx: Any,
    model_manager: Any,
) -> AgentOrchestrator:
    """Récupère ou crée l'orchestrateur partagé.

    Args:
        ctx: CLIContext.
        model_manager: ModelManager.

    Returns:
        Orchestrateur (existant ou nouvellement créé).
    """
    orchestrator = getattr(ctx, "orchestrator", None)
    if orchestrator is not None:
        return orchestrator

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
    # IMPORTANT: assigner au ctx pour que _summarize le voie
    ctx.orchestrator = orchestrator
    return orchestrator


__all__ = ["handle_auto_mode"]
