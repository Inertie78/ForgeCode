# chat/tui/commands/sandbox_cmds.py

"""Slash-commands sandbox : /sandbox."""
from __future__ import annotations

from typing import Any

from forgecode.chat.tui.events.formatters import render_system


class SandboxCommands:
    """Affiche les permissions sandbox."""

    def __init__(self, tui: Any) -> None:
        self.tui = tui

    async def cmd_sandbox(self, _arg: str) -> None:
        try:
            from forgecode.sandbox.permissions import Permission
        except ImportError:
            self.tui.append_rendered(render_system("sandbox indisponible"))
            return
        try:
            perms = list(Permission)
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
            return
        lines = ["Permissions sandbox :"]
        for p in perms:
            lines.append(f"  · {p.name} = {p.value}")
        lines.append("")
        lines.append("(modifier dans .forge/config.toml ou via FORGECODE_SANDBOX_*)")
        self.tui.append_rendered(render_system("\n".join(lines)))
