# chat/tui/layout/status_bar.py

"""Barre de statut (mode, budget, mémoire, follow, spinner)."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import cast

from prompt_toolkit.formatted_text import (
    AnyFormattedText,
    StyleAndTextTuples,
)
from prompt_toolkit.layout import Window
from prompt_toolkit.layout.controls import FormattedTextControl


@dataclass
class UIState:
    """État mutable de l'interface."""

    mode: str = "autonomous"
    budget_used: int = 0
    budget_max: int = 10
    memory_on: bool = False
    follow_on: bool = True
    pending_messages: int = 0
    last_result: str = ""
    running: bool = False
    run_started_at: float = 0.0


class StatusBar:
    """Barre de statut fixe en bas de l'écran."""

    def __init__(self, state: UIState) -> None:
        self.state = state
        self.control = FormattedTextControl(text=self._render)
        self.window = Window(self.control, height=1, style="class:statusbar")

    def _render(self) -> AnyFormattedText:
        s = self.state
        mode_style = {
            "react":      "fg:#4ec9b0 bold",
            "auto":       "fg:#dcdcaa bold",
            "autonomous": "fg:#c586c0 bold",
        }.get(s.mode, "fg:white bold")

        parts: list[tuple[str, str]] = [
            ("class:statusbar", " "),
            (mode_style, f" {s.mode} "),
            ("class:statusbar", "  ·  "),
        ]

        if s.running:
            elapsed = max(0.0, time.monotonic() - s.run_started_at)
            parts.extend([
                ("fg:#dcdcaa bold", f"⏳ run en cours {elapsed:.0f}s"),
                ("class:statusbar", "  ·  "),
            ])

        mem = "on" if s.memory_on else "off"
        mem_style = "fg:#4ec9b0 bold" if s.memory_on else "fg:#808080"
        follow = "ON" if s.follow_on else f"OFF (+{s.pending_messages})"
        follow_style = "fg:#4ec9b0 bold" if s.follow_on else "fg:#dcdcaa bold"

        parts.extend([
            ("fg:#888888", "budget "),
            ("fg:white bold", f"{s.budget_used}/{s.budget_max}"),
            ("class:statusbar", "  ·  "),
            ("fg:#888888", "mémoire "),
            (mem_style, mem),
            ("class:statusbar", "  ·  "),
            ("fg:#888888", "follow "),
            (follow_style, follow),
            ("class:statusbar", "  ·  "),
            ("fg:#666666", "/help"),
        ])

        # Cast pour satisfaire pyright (même pattern que _ft() dans styles.py)
        return cast(StyleAndTextTuples, parts)
