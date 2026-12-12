# chat/tui/layout/composer.py

"""Panneau de saisie utilisateur (avec autocomplétion)."""
from __future__ import annotations

from typing import Callable

from prompt_toolkit.buffer import Buffer
from prompt_toolkit.layout import VSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.dimension import Dimension

from forgecode.chat.tui.completion import SlashCompleter


class ComposerWindow:
    """Panneau de saisie : « > » + Buffer + callback de soumission."""

    def __init__(self, on_submit: Callable[[str], None]) -> None:
        self.buffer = Buffer(
            multiline=False,
            completer=SlashCompleter(),
            complete_while_typing=True,
        )
        self.control = BufferControl(buffer=self.buffer)
        self.prompt_window = Window(
            FormattedTextControl([("class:hint", "> ")]),
            width=2,
            style="class:prompt",
        )
        self.field = Window(
            content=self.control,
            height=Dimension(min=1, max=1),
            style="class:prompt",
        )
        self.window = VSplit([self.prompt_window, self.field])
        self._on_submit = on_submit

    def submit(self) -> None:
        text = self.buffer.text.strip()
        self.buffer.text = ""
        if text:
            self._on_submit(text)
