# chat/tui/commands/dispatch.py

"""Dispatch des slash-commands vers les handlers TUI."""
from __future__ import annotations

from typing import Any

from forgecode.chat.tui.events.formatters import render_system


class SlashDispatcher:
    """Route les entrées « /cmd args » vers les handlers.

    Pour l'instant, gère les commandes locales (/help, /status, /mode,
    /budget). Les commandes mémoire/sandbox viendront en B.3.

    Args:
        tui: l'instance ChatTUI (accès à state, append_rendered, app).
    """

    def __init__(self, tui: Any) -> None:
        self.tui = tui

    def handle(self, text: str) -> None:
        parts = text[1:].split(maxsplit=1)
        cmd = parts[0]
        arg = parts[1] if len(parts) > 1 else ""

        handler = getattr(self, f"_cmd_{cmd}", None)
        if handler is None:
            self.tui.append_rendered(render_system(f"commande inconnue : /{cmd}"))
            self.tui.app.invalidate()
            return
        handler(arg)
        self.tui.app.invalidate()

    def _cmd_help(self, _arg: str) -> None:
        self.tui.append_rendered(render_system(
            "Commandes : /help · /status · /mode react|auto|autonomous · /budget <n>"
        ))

    def _cmd_status(self, _arg: str) -> None:
        s = self.tui.state
        self.tui.append_rendered(render_system(
            f"mode={s.mode} budget={s.budget_used}/{s.budget_max} "
            f"mémoire={'on' if s.memory_on else 'off'} "
            f"follow={'ON' if s.follow_on else 'OFF'}"
        ))

    def _cmd_mode(self, arg: str) -> None:
        if arg in ("react", "auto", "autonomous"):
            self.tui.state.mode = arg
            self.tui.append_rendered(render_system(f"mode → {arg}"))
        else:
            self.tui.append_rendered(render_system(
                "usage: /mode react|auto|autonomous"
            ))

    def _cmd_budget(self, arg: str) -> None:
        if arg.isdigit():
            self.tui.state.budget_max = int(arg)
            self.tui.append_rendered(render_system(f"budget max → {arg}"))
        else:
            self.tui.append_rendered(render_system("usage: /budget <n>"))
