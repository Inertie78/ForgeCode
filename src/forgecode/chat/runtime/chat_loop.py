# chat/runtime/chat_loop.py

from __future__ import annotations

from pathlib import Path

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


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _resolve_models_config() -> Path:
    """
    Résout le chemin de config/models.json.

    Ordre de priorité :
        1. CWD (lancement depuis la racine ForgeCode)
        2. À côté du package forgecode (install editable / wheel)

    Raises:
        FileNotFoundError : si aucun des deux n'existe.
    """
    cwd_cfg = Path("config/models.json")
    if cwd_cfg.is_file():
        return cwd_cfg

    # Package root : .../forgecode/__init__.py → remonter d'un cran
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
    """
    Construit un AgentOrchestrator via OrchestratorConfig.

    IMPORTANT : `llm=None` volontairement, pour que l'orchestrateur
    utilise des LazyLLM (chargement à la demande) et évite les
    segfaults liés aux évictions mono-instance précoces.

    Fallback : si l'API config-based n'existe pas (version ancienne
    de l'orchestrateur), on retombe sur l'API legacy.
    """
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

    _refresh_static(ui_state, ctx, model_manager)
    await _refresh_all(ui_state, ctx)

    renderer.render_layout(ui_state)


async def _process_auto(
    user_input,
    renderer,
    ui_state,
    ctx,
    model_manager,
) -> None:
    """Traite un message en mode auto."""
    await handle_auto_mode(user_input, renderer, ui_state, ctx, model_manager)

    await _refresh_all(ui_state, ctx)
    refresh_context_panel(ui_state, ctx)

    renderer.render_layout(ui_state)


async def _process_normal(
    user_input,
    renderer,
    ui_state,
    ctx,
    model_manager,
) -> None:
    """Traite un message en mode normal."""
    await handle_normal_mode(user_input, renderer, ui_state, ctx, model_manager)

    await _refresh_all(ui_state, ctx)
    refresh_context_panel(ui_state, ctx)

    renderer.render_layout(ui_state)


# ---------------------------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------------------------


async def interactive_chat(
    auto: bool = False,
    workspace_root: str = "workspace",
) -> None:
    """
    Boucle interactive principale de ForgeCode.

    EOFError est considéré comme une fermeture normale de stdin.
    Cela permet notamment de lancer la CLI avec un stdin fermé sans
    générer une erreur applicative.

    Args:
        auto            : démarre en mode auto (/auto) si True.
        workspace_root  : racine du workspace de l'agent.
    """

    renderer = ChatRenderer(None)

    # --- Résolution du chemin config ---
    models_config_path = _resolve_models_config()
    logger.info("🔍 Loading models from %s", models_config_path)
    model_manager = load_models_from_config(str(models_config_path))

    # --- Mémoire + orchestrateur partagés (source de vérité unique) ---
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

            renderer.render_user_message(user_input)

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
            logger.info("🔍 Input stream closed; exiting chat loop.")
            break

        except Exception as exc:
            logger.exception("💥 Error in chat loop: %s", exc)

            if ctx.console is not None:
                ctx.console.error(f"Unexpected error: {exc}")
