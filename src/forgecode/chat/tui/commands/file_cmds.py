# chat/tui/commands/file_cmds.py

"""Slash-commands fichiers : /files, /run <objective>."""
from __future__ import annotations

from collections.abc import Coroutine
from pathlib import Path
from typing import Any, Callable

from forgecode.chat.tui.events.formatters import render_system


RunCallback = Callable[[str], Coroutine[Any, Any, None]]


class FileCommands:
    """Liste les fichiers, lance des runs."""

    def __init__(self, tui: Any, on_run: RunCallback | None = None) -> None:
        self.tui = tui
        self._on_run = on_run

    async def cmd_files(self, _arg: str) -> None:
        workspace = Path("workspace").resolve()
        if not workspace.exists():
            self.tui.append_rendered(render_system(
                f"workspace introuvable : {workspace}"
            ))
            return
        try:
            files = sorted(
                p.relative_to(workspace)
                for p in workspace.rglob("*")
                if p.is_file() and not p.name.startswith(".")
            )
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur scan: {exc}"))
            return
        if not files:
            self.tui.append_rendered(render_system(
                "aucun fichier dans le workspace"
            ))
            return
        lines = [f"Fichiers du workspace ({len(files)}) :"]
        for f in files[:50]:
            lines.append(f"  · {f}")
        if len(files) > 50:
            lines.append(f"  ... et {len(files) - 50} autres")
        self.tui.append_rendered(render_system("\n".join(lines)))

    async def cmd_run(self, arg: str) -> None:
        objective = arg.strip()
        if not objective:
            self.tui.append_rendered(render_system("usage: /run <objective>"))
            return
        # Vérifie le mode courant
        mode = self.tui.state.mode
        if mode != "autonomous":
            self.tui.append_rendered(render_system(
                f"⚠️ /run n'est disponible qu'en mode autonomous "
                f"(mode actuel : {mode}). Utilisez /mode autonomous."
            ))
            return
        if self._on_run is None:
            self.tui.append_rendered(render_system(
                "run indisponible (callback non configuré)"
            ))
            return
        self.tui.append_rendered(render_system(
            f"🤖 lancement du run : {objective}"
        ))
        try:
            await self._on_run(objective)
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
