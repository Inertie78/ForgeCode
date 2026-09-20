# cli/ui/renderer.py

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Tuple, Optional
import os
import textwrap

from rich.console import Console, Group
from rich.layout import Layout
from rich.panel import Panel
from rich.text import Text
from .state import UIState

from .panels import (
    build_context_panel,
    build_memory_panel,
    build_model_panel,
    build_status_panel,
    build_tools_panel,
    build_logs_panel,
    build_timeline_panel,
    build_patch_panel,
)

if TYPE_CHECKING:
    from cli.core.console import ForgeConsole

class ChatRenderer:
    """
    Renderer SANS Live, compatible avec TOUS les terminaux.

    Utilise Rich uniquement pour l’UI, pas pour les messages assistant.
    """

    def __init__(
        self,
        console: ForgeConsole | None = None,
    ) -> None:
        self.console: ForgeConsole | None = console

        self.messages: List[Tuple[str, str]] = []
        self.streaming_index: Optional[int] = None
        self.ui_state: Optional[UIState] = None

        self.chat_scroll = 0
        self.render_lock = False

    # -------------------------------------------------------------------------
    # PUBLIC API
    # -------------------------------------------------------------------------

    def render_layout(self, state: UIState) -> None:
        self.ui_state = state
        self._draw()

    def render_user_message(self, message: str) -> None:
        self.messages.append(("user", message))
        self.chat_scroll = 0

    # -------------------------------------------------------------------------
    # STREAMING
    # -------------------------------------------------------------------------

    def start_stream_message(self) -> None:
        self.streaming_index = len(self.messages)
        self.messages.append(("assistant", ""))
        self.chat_scroll = 0

    def update_stream_message(self, text: str) -> None:
        if self.streaming_index is not None:
            self.messages[self.streaming_index] = (
                "assistant",
                text,
            )

        self.chat_scroll = 0

    def end_stream_message(self, text: str) -> None:
        if self.streaming_index is not None:
            self.messages[self.streaming_index] = (
                "assistant",
                text,
            )

        self.streaming_index = None
        self.chat_scroll = 0

    # -------------------------------------------------------------------------
    # INTERNAL
    # -------------------------------------------------------------------------

    def _draw(self) -> None:
        if self.render_lock:
            return

        self.render_lock = True

        try:
            # Effacer l’écran
            os.system("clear")

            layout = self._build_layout_with_messages()

            # Console Rich indépendante
            Console().print(layout)

        finally:
            self.render_lock = False

    # -------------------------------------------------------------------------
    # LAYOUT
    # -------------------------------------------------------------------------

    def _build_layout_with_messages(self) -> Layout:
        state = self.ui_state
        assert state is not None

        layout = Layout()

        # 3 colonnes : chat | side | right
        layout.split_row(
            Layout(name="chat", ratio=4),
            Layout(name="side", ratio=1, minimum_size=32),
            Layout(name="right", ratio=1, minimum_size=32),
        )

        layout["chat"].update(
            self._build_chat_panel()
        )

        layout["side"].update(
            self._build_side_panels(state)
        )

        layout["right"].update(
            self._build_right_panels(state)
        )

        return layout

    # -------------------------------------------------------------------------
    # CHAT PANEL
    # -------------------------------------------------------------------------

    def _build_chat_panel(self) -> Panel:
        size = Console().size

        terminal_width = getattr(
            size,
            "width",
            120,
        )

        terminal_height = getattr(
            size,
            "height",
            40,
        )

        chat_width = max(
            20,
            int((terminal_width * 0.60) - 8),
        )

        max_visible_lines = max(
            10,
            terminal_height - 8,
        )

        rendered_lines: List[Text] = []

        for role, msg in self.messages:
            prefix = (
                "You"
                if role == "user"
                else "ForgeCode"
            )

            style = (
                "bold white"
                if role == "user"
                else "bold cyan"
            )

            rendered_lines.append(
                Text(
                    f"{prefix}:",
                    style=style,
                )
            )

            for raw_line in (
                msg.splitlines() or [""]
            ):
                wrapped = textwrap.wrap(
                    raw_line,
                    width=chat_width,
                    replace_whitespace=False,
                    drop_whitespace=False,
                    break_long_words=True,
                )

                if wrapped:
                    for line in wrapped:
                        rendered_lines.append(
                            Text.from_markup(line)
                        )
                else:
                    rendered_lines.append(
                        Text.from_markup("")
                    )

            rendered_lines.append(
                Text("")
            )

        total_lines = len(rendered_lines)

        max_scroll = max(
            0,
            total_lines - max_visible_lines,
        )

        self.chat_scroll = max(
            0,
            min(
                self.chat_scroll,
                max_scroll,
            ),
        )

        end = total_lines - self.chat_scroll
        start = max(
            0,
            end - max_visible_lines,
        )

        visible_lines = (
            rendered_lines[start:end]
            or [Text("")]
        )

        return Panel(
            Group(*visible_lines),
            title=f"Chat ({total_lines} lines)",
            border_style="white",
            padding=(1, 1),
        )

    # -------------------------------------------------------------------------
    # SIDE PANELS
    # -------------------------------------------------------------------------

    def _build_side_panels(
        self,
        state: UIState,
    ) -> Layout:
        side = Layout()

        side.split_column(
            Layout(
                build_context_panel(state.context),
                size=8,
            ),
            Layout(
                build_memory_panel(state.memory),
                size=8,
            ),
            Layout(
                build_tools_panel(state.tools),
                size=8,
            ),
            Layout(
                build_model_panel(state.model),
                size=8,
            ),
            Layout(
                build_status_panel(state.status),
                size=8,
            ),
            Layout(
                Panel(
                    build_logs_panel(state.logs),
                    title=(
                        f"Logs ({len(state.logs.logs)} lines)"
                    ),
                    border_style="bright_red",
                    style="dim",
                    padding=(1, 1),
                ),
                size=11,
            ),
        )

        return side

    # -------------------------------------------------------------------------
    # RIGHT PANELS
    # -------------------------------------------------------------------------

    def _build_right_panels(
        self,
        state: UIState,
    ) -> Layout:
        right = Layout()

        right.split_column(
            Layout(
                build_timeline_panel(state.timeline),
                size=12,
            ),
            Layout(
                build_patch_panel(state.patch),
                ratio=1,
            ),
        )

        return right
