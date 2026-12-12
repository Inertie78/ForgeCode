# chat/tui/layout/status_bar.py

"""Barre de statut (mode, budget, mémoire, follow)."""
from __future__ import annotations

from dataclasses import dataclass

from prompt_toolkit.formatted_text import AnyFormattedText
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
        mem = "on" if s.memory_on else "off"
        mem_style = "fg:#4ec9b0 bold" if s.memory_on else "fg:#808080"
        follow = "ON" if s.follow_on else f"OFF (+{s.pending_messages})"
        follow_style = "fg:#4ec9b0 bold" if s.follow_on else "fg:#dcdcaa bold"
        return [
            ("class:statusbar", " "),
            (mode_style, f" {s.mode} "),
            ("class:statusbar", "  "),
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
        ]
