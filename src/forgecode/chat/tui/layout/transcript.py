# chat/tui/layout/transcript.py

"""Panneau transcript — buffer scrollable en lecture seule."""
from __future__ import annotations

from typing import cast

from prompt_toolkit.buffer import Buffer
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.layout import Window
from prompt_toolkit.layout.controls import BufferControl


class TranscriptWindow:
    """Wrapper autour d'un Buffer + Window pour le transcript."""

    def __init__(self) -> None:
        self.buffer = Buffer(read_only=False)
        self.control = BufferControl(buffer=self.buffer, focusable=False)
        self.window = Window(
            content=self.control,
            style="class:transcript",
            wrap_lines=True,
        )

    def append_ft(self, ft: FormattedText) -> None:
        """Ajoute du FormattedText dans le buffer (converti en texte brut)."""
        items = cast(list[tuple[str, str]], list(ft))
        text = "".join(t for _, t in items)
        self.buffer.insert_text(text)
        self.buffer.cursor_position = len(self.buffer.text)
