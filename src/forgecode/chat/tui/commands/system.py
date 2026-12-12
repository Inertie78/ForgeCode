# chat/tui/commands/system.py

"""Slash-commands système : /help, /status, /mode, /budget, /quit."""
from __future__ import annotations

from typing import Any

from forgecode.chat.tui.events.formatters import render_system


class SystemCommands:
    """Commandes locales (état de la TUI)."""

    def __init__(self, tui: Any) -> None:
        self.tui = tui

    async def cmd_help(self, _arg: str) -> None:
        self.tui.append_rendered(render_system(
            "Commandes disponibles :\n"
            "  /help                         Cette aide\n"
            "  /status                       État actuel de la session\n"
            "  /mode react|auto|autonomous   Change le mode\n"
            "  /budget <n>                   Budget max d'itérations\n"
            "  /run <objective>              Lance un run autonome\n"
            "  /model list                   Liste les modèles\n"
            "  /model current                Modèle courant\n"
            "  /model use <name>             Change de modèle\n"
            "  /files                        Liste les fichiers du workspace\n"
            "  /memory stats                 Stats mémoire procédurale\n"
            "  /memory forget <id>           Supprime un record\n"
            "  /memory show <id>             Détail d'un record\n"
            "  /sandbox                      Permissions sandbox\n"
            "  /quit ou /exit                Quitter"
        ))

    async def cmd_status(self, _arg: str) -> None:
        s = self.tui.state
        self.tui.append_rendered(render_system(
            f"mode={s.mode} budget={s.budget_used}/{s.budget_max} "
            f"mémoire={'on' if s.memory_on else 'off'} "
            f"follow={'ON' if s.follow_on else 'OFF'}"
        ))

    async def cmd_mode(self, arg: str) -> None:
        if arg in ("react", "auto", "autonomous"):
            self.tui.state.mode = arg
            self.tui.append_rendered(render_system(f"mode → {arg}"))
        else:
            self.tui.append_rendered(render_system(
                "usage: /mode react|auto|autonomous"
            ))

    async def cmd_budget(self, arg: str) -> None:
        if arg.isdigit():
            self.tui.state.budget_max = int(arg)
            self.tui.append_rendered(render_system(f"budget max → {arg}"))
        else:
            self.tui.append_rendered(render_system("usage: /budget <n>"))

    async def cmd_quit(self, _arg: str) -> None:
        self.tui.app.exit()

    async def cmd_exit(self, _arg: str) -> None:
        self.tui.app.exit()
