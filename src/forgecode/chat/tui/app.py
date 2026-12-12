# chat/tui/app.py

"""Application TUI ForgeCode.

Lance une interface prompt_toolkit scrollable, avec :
  - transcript (panneau de messages)
  - status bar (mode, budget, mémoire, follow)
  - composer (saisie + slash-commands)
  - banner fixe en haut

Modes :
  - ``tui_chat(workspace, mock=False)`` : point d'entrée prod
  - ``python -m forgecode.chat.tui.app [--mock]`` : standalone
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

from prompt_toolkit import Application
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import HSplit, Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.layout.dimension import Dimension

from forgecode.chat.tui.commands.dispatch import SlashDispatcher
from forgecode.chat.tui.config import resolve_models_config
from forgecode.chat.tui.events.consumer import LoopConsumer
from forgecode.chat.tui.events.formatters import (
    render_banner,
    render_system,
    render_user,
)
from forgecode.chat.tui.layout.composer import ComposerWindow
from forgecode.chat.tui.layout.status_bar import StatusBar, UIState
from forgecode.chat.tui.layout.transcript import TranscriptWindow
from forgecode.chat.tui.styles import STYLE, _separator


class ChatTUI:
    """Application TUI principale."""

    def __init__(self) -> None:
        self.state = UIState()
        self.transcript = TranscriptWindow()
        self.composer = ComposerWindow(on_submit=self._handle_submit)
        self.status = StatusBar(self.state)
        self.dispatcher = SlashDispatcher(self)
        self._first_block = True
        self._bus: Any = None

        self.banner_window = Window(
            FormattedTextControl(text=render_banner),
            height=3,
            width=Dimension(weight=1),
            style="class:transcript",
        )

        root = HSplit([
            self.banner_window,
            self.transcript.window,
            self.status.window,
            self.composer.window,
        ])
        self.layout = Layout(root, focused_element=self.composer.field)
        self.app = Application(
            layout=self.layout,
            style=STYLE,
            full_screen=True,
            mouse_support=True,
            key_bindings=self._build_keys(),
        )

    def _build_keys(self) -> KeyBindings:
        kb = KeyBindings()

        @kb.add("c-c")
        def _(event: Any) -> None:
            event.app.exit()

        @kb.add("enter")
        def _(event: Any) -> None:
            self.composer.submit()

        @kb.add("pageup", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(-10)

        @kb.add("pagedown", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(+10)

        @kb.add("<scroll-up>", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(-3)

        @kb.add("<scroll-down>", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(+3)

        return kb

    # ------------------------------------------------------------------
    # Scroll / follow
    # ------------------------------------------------------------------

    def _total_lines(self) -> int:
        return self.transcript.buffer.text.count("\n") + 1

    def _visible_height(self) -> int:
        info = self.transcript.window.render_info
        return info.window_height if info else 20

    def _content_height(self) -> int:
        info = self.transcript.window.render_info
        return info.content_height if info else self._total_lines()

    def _max_scroll(self) -> int:
        return max(0, self._content_height() - self._visible_height())

    def _scroll_by(self, delta: int) -> None:
        w = self.transcript.window
        max_scroll = self._max_scroll()
        current = w.vertical_scroll
        new_scroll = max(0, min(current + delta, max_scroll))
        w.vertical_scroll = new_scroll

        if new_scroll >= max_scroll:
            self.state.follow_on = True
            self.state.pending_messages = 0
        else:
            self.state.follow_on = False
        self.app.invalidate()

    def _scroll_to_bottom(self) -> None:
        self.transcript.window.vertical_scroll = self._max_scroll()

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------

    def append_rendered(self, ft: Any) -> None:
        if not self._first_block:
            self.transcript.append_ft(_separator())
        self._first_block = False
        self.transcript.append_ft(ft)
        if self.state.follow_on:
            self._scroll_to_bottom()
        else:
            self.state.pending_messages += 1
        self.app.invalidate()

    def _handle_submit(self, text: str) -> None:
        """Key binding sync → crée une tâche async."""
        asyncio.create_task(self._process_input(text))

    async def _process_input(self, text: str) -> None:
        """Traite l'entrée (async — peut await)."""
        if text.startswith("/"):
            await self.dispatcher.handle(text)
        else:
            self.append_rendered(render_user(text))
            self.append_rendered(render_system(
                "(mode interactif — utilisez /run pour lancer un objectif)"
            ))
            self.state.follow_on = True
            self.state.pending_messages = 0
            self.app.invalidate()

    async def _run_objective(self, objective: str) -> None:
        """Lance un AutonomousLoop réel sur l'objective demandé."""
        if self._bus is None:
            self.append_rendered(render_system(
                "(bus non initialisé — lancez via forge chat)"
            ))
            return
        workspace = Path("workspace").resolve()
        try:
            await _run_real_loop(self._bus, workspace, objective=objective)
        except Exception as exc:  # noqa: BLE001
            self.append_rendered(render_system(f"run failed: {exc}"))


# =============================================================================
# tui_chat — point d'entrée réel
# =============================================================================

async def tui_chat(
    workspace_root: str = "workspace",
    mock: bool = False,
) -> None:
    """Lance la TUI branchée sur un orchestrateur (réel ou mocké)."""
    forgecode_logger = logging.getLogger("forgecode")
    old_handlers = list(forgecode_logger.handlers)
    old_level = forgecode_logger.level

    for h in old_handlers:
        forgecode_logger.removeHandler(h)
    forgecode_logger.setLevel(logging.CRITICAL)

    log_file = Path("forgecode_tui.log")

    try:
        from forgecode.agents.orchestrator.events.bus import AgentEventBus

        tui = ChatTUI()
        bus = AgentEventBus()
        tui._bus = bus
        workspace = Path(workspace_root).resolve()
        workspace.mkdir(exist_ok=True)

        consumer = LoopConsumer(tui)
        consumer.subscribe(bus)

        tui.append_rendered(render_system(
            f"TUI ForgeCode ({'mock' if mock else 'live'}) — tapez /help"
        ))

        bus.start()

        with open(log_file, "w", encoding="utf-8") as file_handle, \
                redirect_stdout(file_handle), redirect_stderr(file_handle):
            try:
                if mock:
                    from forgecode.chat.tui.mock import run_fake_loop
                    run_task = asyncio.create_task(run_fake_loop(bus, workspace))
                else:
                    run_task = asyncio.create_task(_run_real_loop(bus, workspace))

                try:
                    await tui.app.run_async()
                finally:
                    run_task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await run_task
            finally:
                await bus.stop()
    finally:
        for h in old_handlers:
            forgecode_logger.addHandler(h)
        forgecode_logger.setLevel(old_level)


async def _run_real_loop(
    bus: Any,
    workspace: Path,
    objective: str = "create hello.txt with content 'hello world'",
) -> Any:
    """Lance un AutonomousLoop réel sur un vrai AgentOrchestrator."""
    from forgecode.agents.orchestrator.config import OrchestratorConfig
    from forgecode.agents.orchestrator.base import AgentOrchestrator
    from forgecode.core.agent.autonomous_loop import AutonomousLoop
    from forgecode.core.agent.types import Budget
    from forgecode.core.planning.autonomous_planner import AutonomousPlanner
    from forgecode.core.planning.semantic_evaluator import SemanticEvaluator
    from forgecode.models.core.bootstrap import load_models_from_config

    try:
        models_config_path = resolve_models_config()
        model_manager = load_models_from_config(str(models_config_path))
        config = OrchestratorConfig(
            llm=None,
            model_manager=model_manager,
            workspace_root=str(workspace),
        )
        orch = AgentOrchestrator(config=config)
    except Exception as exc:  # noqa: BLE001
        logging.getLogger("forgecode.chat.tui").warning(
            "orchestrator unavailable: %s", exc,
        )
        return None

    loop_obj = AutonomousLoop(
        planner=AutonomousPlanner(
            llm=orch.llm,
            memory=orch.components.procedural_memory,
            recall_k=3,
        ),
        evaluator=SemanticEvaluator(llm=orch.llm),
        memory=orch.components.procedural_memory,
        orchestrator=orch,
        budget=Budget(max_iterations=10, max_seconds=600, max_tokens=100_000),
    )
    try:
        return await loop_obj.run(objective, workspace)
    except Exception as exc:  # noqa: BLE001
        logging.getLogger("forgecode.chat.tui").exception(
            "run failed: %s", exc,
        )
        return None


# =============================================================================
# Standalone main (dev)
# =============================================================================

def main() -> None:
    """Lance la TUI en standalone (développement)."""
    parser = argparse.ArgumentParser(description="ForgeCode TUI")
    parser.add_argument(
        "--mock", action="store_true",
        help="Utilise un LLM factice (pas d'Ollama requis)",
    )
    parser.add_argument(
        "--workspace", default="workspace",
        help="Racine du workspace (défaut: workspace)",
    )
    args = parser.parse_args()

    asyncio.run(tui_chat(workspace_root=args.workspace, mock=args.mock))


if __name__ == "__main__":
    main()
