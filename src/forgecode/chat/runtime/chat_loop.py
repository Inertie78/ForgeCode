# chat/runtime/chat_loop.py

from __future__ import annotations


from forgecode.core.logger import LoggerManager, UILogHandler
from forgecode.models.core.bootstrap import load_models_from_config
from forgecode.chat.commands.base import CLIContext
from forgecode.chat.runtime.router import CommandRouter
from forgecode.chat.ui.renderer import ChatRenderer
from ..core.input_utils import smart_input
from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.memory.manager import MemoryManager
from ..core.chat_modes import handle_auto_mode, handle_normal_mode
from ..ui.state_factory import (
    build_ui_state,
    refresh_model_panel,
    refresh_memory_and_timeline,
    refresh_context_panel,
    refresh_tools_panel,
    refresh_patch_panel,
    refresh_status_panel,
)


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


async def _refresh_all(ui_state, ctx) -> None:
    """Rafraîchit tous les panneaux dépendants de la mémoire agentique."""
    orch = getattr(ctx, "orchestrator", None)
    if orch is None:
        return

    mem = getattr(orch, "memory", None)
    if mem is None:
        components = getattr(orch, "components", None)
        mem = getattr(components, "memory", None)
    if mem is None:
        return

    events = await mem.get_events()

    refresh_memory_and_timeline(ui_state, events)
    refresh_tools_panel(ui_state, events)
    refresh_patch_panel(ui_state, events)
    refresh_status_panel(ui_state, ctx)


def _refresh_static(ui_state, ctx, model_manager) -> None:
    """Rafraîchit les panneaux statiques."""
    refresh_model_panel(ui_state, model_manager)
    refresh_context_panel(ui_state, ctx)


async def _process_command(
    user_input,
    router,
    ui_state,
    ctx,
    model_manager,
    renderer,
) -> None:
    """Traite une commande /..."""
    await router.handle(user_input)

    _refresh_static(
        ui_state,
        ctx,
        model_manager,
    )

    await _refresh_all(
        ui_state,
        ctx,
    )

    renderer.render_layout(ui_state)


async def _process_auto(
    user_input,
    renderer,
    ui_state,
    ctx,
    model_manager,
) -> None:
    """Traite un message en mode auto."""
    await handle_auto_mode(
        user_input,
        renderer,
        ui_state,
        ctx,
        model_manager,
    )

    await _refresh_all(
        ui_state,
        ctx,
    )

    refresh_context_panel(
        ui_state,
        ctx,
    )

    renderer.render_layout(ui_state)


async def _process_normal(
    user_input,
    renderer,
    ui_state,
    ctx,
    model_manager,
) -> None:
    """Traite un message en mode normal."""
    await handle_normal_mode(
        user_input,
        renderer,
        ui_state,
        ctx,
        model_manager,
    )

    await _refresh_all(
        ui_state,
        ctx,
    )

    refresh_context_panel(
        ui_state,
        ctx,
    )

    renderer.render_layout(ui_state)


# ---------------------------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------------------------


async def interactive_chat(auto: bool = False) -> None:
    """
    Boucle interactive principale de ForgeCode.

    EOFError est considéré comme une fermeture normale de stdin.
    Cela permet notamment de lancer la CLI avec un stdin fermé sans
    générer une erreur applicative.
    """

    renderer = ChatRenderer(None)

    model_manager = load_models_from_config("config/models.json")

    # --- Mémoire + orchestrateur partagés (source de vérité unique) ---
    memory = MemoryManager().get_memory()

    model_name = model_manager.get_current()
    if model_name is None:
        raise RuntimeError(
            "Aucun modèle courant configuré — vérifie config/models.json"
        )
    model = model_manager.get(model_name)

    orchestrator = AgentOrchestrator(
        llm=model,
        memory=memory,
        workspace_root="workspace",
        min_score=80,
        model_manager=model_manager,
    )

    ctx = CLIContext.create(
        renderer=renderer,
        model_manager=model_manager,
        workspace_root="workspace",
        orchestrator=orchestrator,
        memory=memory,                # ← injecté
    )

    if ctx.console is None:
        raise RuntimeError(
            "CLIContext.create() failed to initialize ForgeConsole"
        )

    renderer.console = ctx.console

    router = CommandRouter(ctx)
    ui_state = build_ui_state(model_manager)

    UILogHandler.attach_ui_state(ui_state)

    logger.info("🔍 ForgeCode UI initialized")

    renderer.messages.clear()
    renderer.chat_scroll = 0

    while True:
        try:
            renderer.render_layout(ui_state)

            user_input = await smart_input("> ")

            if not user_input.strip():
                continue

            if user_input.startswith("/"):
                await _process_command(
                    user_input,
                    router,
                    ui_state,
                    ctx,
                    model_manager,
                    renderer,
                )
                continue

            renderer.render_user_message(
                user_input
            )

            if auto:
                await _process_auto(
                    user_input,
                    renderer,
                    ui_state,
                    ctx,
                    model_manager,
                )
            else:
                await _process_normal(
                    user_input,
                    renderer,
                    ui_state,
                    ctx,
                    model_manager,
                )

        except (KeyboardInterrupt, EOFError):
            logger.info(
                "🔍 Input stream closed; exiting chat loop."
            )
            break

        except Exception as exc:
            logger.exception(
                "💥 Error in chat loop: %s",
                exc,
            )

            if ctx.console is not None:
                ctx.console.error(
                    f"Unexpected error: {exc}"
                )
