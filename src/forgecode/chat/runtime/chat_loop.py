# chat/runtime/chat_loop.py

from __future__ import annotations

from typing import Any

from pathlib import Path
from typing import TYPE_CHECKING

from forgecode.core.logger import LoggerManager, UILogHandler
from forgecode.models.core.bootstrap import load_models_from_config
from forgecode.chat.commands.base import CLIContext
from forgecode.chat.runtime.router import CommandRouter
from forgecode.chat.ui.renderer import ChatRenderer
from ..core.input_utils import smart_input
from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.orchestrator.config import OrchestratorConfig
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

if TYPE_CHECKING:
    from forgecode.agents.orchestrator.events.bus import AgentEventBus


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _resolve_models_config() -> Path:
    """Résout le chemin de config/models.json (CWD puis package)."""
    cwd_cfg = Path("config/models.json")
    if cwd_cfg.is_file():
        return cwd_cfg

    try:
        import forgecode
        pkg_root = Path(forgecode.__file__).resolve().parent.parent
        pkg_cfg = pkg_root / "config" / "models.json"
        if pkg_cfg.is_file():
            return pkg_cfg
    except Exception:
        pass

    raise FileNotFoundError(
        "config/models.json introuvable. Lance ForgeCode depuis la racine "
        "du projet, ou définis FORGECODE_CONFIG pour un chemin absolu."
    )


def _build_orchestrator(
    model_manager,
    memory,
    workspace_root: str,
) -> AgentOrchestrator:
    """Construit un AgentOrchestrator via OrchestratorConfig (LazyLLM)."""
    try:
        config = OrchestratorConfig(
            llm=None,
            model_manager=model_manager,
            workspace_root=workspace_root,
            memory=memory,
        )
        return AgentOrchestrator(config=config)
    except TypeError as exc:
        current_name = model_manager.get_current()
        if current_name is None:
            raise RuntimeError(
                "Aucun modèle courant configuré — vérifie config/models.json"
            ) from exc

        model = model_manager.get(current_name)
        return AgentOrchestrator(
            llm=model,
            memory=memory,
            workspace_root=workspace_root,
            min_score=80,
            model_manager=model_manager,
        )


async def _refresh_all(ui_state, ctx) -> None:
    """
    Rafraîchit les panneaux depuis le bus d'events (source de vérité unique).

    Fallback : ShortTermMemory legacy si le bus est absent (tests, anciens
    orchestrators).
    """
    orch = getattr(ctx, "orchestrator", None)
    if orch is None:
        return

    # Priorité 1 : bus d'events
    bus: "AgentEventBus | None" = getattr(orch, "event_bus", None)
    if bus is not None:
        events = bus.to_legacy_events()
        refresh_memory_and_timeline(ui_state, events)
        refresh_tools_panel(ui_state, events)
        refresh_patch_panel(ui_state, events)
        refresh_status_panel(ui_state, ctx)
        return

    # Fallback : ShortTermMemory legacy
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
    refresh_model_panel(ui_state, model_manager)
    refresh_context_panel(ui_state, ctx)


async def _process_command(
    user_input, router, ui_state, ctx, model_manager, renderer,
) -> None:
    await router.handle(user_input)
    _refresh_static(ui_state, ctx, model_manager)
    await _refresh_all(ui_state, ctx)
    renderer.render_layout(ui_state)


async def _process_auto(
    user_input, renderer, ui_state, ctx, model_manager,
) -> None:
    await handle_auto_mode(user_input, renderer, ui_state, ctx, model_manager)
    await _refresh_all(ui_state, ctx)
    refresh_context_panel(ui_state, ctx)
    renderer.render_layout(ui_state)


async def _process_normal(
    user_input, renderer, ui_state, ctx, model_manager,
) -> None:
    await handle_normal_mode(user_input, renderer, ui_state, ctx, model_manager)
    await _refresh_all(ui_state, ctx)
    refresh_context_panel(ui_state, ctx)
    renderer.render_layout(ui_state)

# ---------------------------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------------------------

def _setup_chat_context(
    renderer: ChatRenderer,
    model_manager: Any,
    workspace_root: str,
) -> tuple[CLIContext, Any, Any]:
    """
    Crée et configure le contexte de chat.

    Returns:
        (ctx, orchestrator, ui_state)
    """
    memory = MemoryManager().get_memory()
    orchestrator = _build_orchestrator(
        model_manager=model_manager,
        memory=memory,
        workspace_root=workspace_root,
    )
    ctx = CLIContext.create(
        renderer=renderer,
        model_manager=model_manager,
        workspace_root=workspace_root,
        orchestrator=orchestrator,
        memory=memory,
    )
    if ctx.console is None:
        raise RuntimeError("CLIContext.create() failed to initialize ForgeConsole")
    renderer.console = ctx.console
    ui_state = build_ui_state(model_manager)
    UILogHandler.attach_ui_state(ui_state)
    return ctx, orchestrator, ui_state


async def _run_chat_loop(
    renderer: ChatRenderer,
    router: CommandRouter,
    ui_state: Any,
    ctx: CLIContext,
    model_manager: Any,
    auto: bool,
) -> None:
    """Boucle principale du chat."""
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
                    user_input, router, ui_state, ctx, model_manager, renderer,
                )
                continue

            renderer.render_user_message(user_input)

            if auto:
                await _process_auto(
                    user_input, renderer, ui_state, ctx, model_manager,
                )
            else:
                await _process_normal(
                    user_input, renderer, ui_state, ctx, model_manager,
                )
        except (KeyboardInterrupt, EOFError):
            logger.info("🔍 Input stream closed; exiting chat loop.")
            break
        except Exception as exc:
            logger.exception("💥 Error in chat loop: %s", exc)
            if ctx.console is not None:
                ctx.console.error(f"Unexpected error: {exc}")


async def interactive_chat(
    auto: bool = False,
    workspace_root: str = "workspace",
) -> None:
    """Boucle interactive principale de ForgeCode."""
    renderer = ChatRenderer(None)

    # Résolution du chemin config
    models_config_path = _resolve_models_config()
    logger.info("🔍 Loading models from %s", models_config_path)
    model_manager = load_models_from_config(str(models_config_path))

    # Setup contexte
    ctx, orchestrator, ui_state = _setup_chat_context(
        renderer, model_manager, workspace_root,
    )
    router = CommandRouter(ctx)

    # Démarrer le bus
    bus = getattr(orchestrator, "event_bus", None)
    logger.info("🔍 [DEBUG] orchestrator type=%s, bus=%r", type(orchestrator).__name__, bus)
    if bus is not None:
        await bus.start()
        logger.info("🔍 AgentEventBus started")
    else:
        logger.error("🚨 [DEBUG] orchestrator.event_bus is None — bus jamais démarré !")

    logger.info("🔍 ForgeCode UI initialized")

    try:
        await _run_chat_loop(
            renderer, router, ui_state, ctx, model_manager, auto,
        )
    finally:
        if bus is not None:
            await bus.stop()
            logger.info("🔍 AgentEventBus stopped")
