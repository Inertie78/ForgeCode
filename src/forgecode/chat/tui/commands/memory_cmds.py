# chat/tui/commands/memory_cmds.py

"""Slash-commands mémoire procédurale : /memory stats|forget|show."""
from __future__ import annotations

from typing import Any

from forgecode.chat.tui.events.formatters import render_system


class MemoryCommands:
    """Gestion de la mémoire procédurale (bloc 33)."""

    def __init__(self, tui: Any) -> None:
        self.tui = tui
        self._memory: Any | None = None

    def _get_memory(self) -> Any | None:
        if self._memory is not None:
            return self._memory
        try:
            from forgecode.memory.procedural import (
                build_default_procedural_memory,
            )
            self._memory = build_default_procedural_memory()
            return self._memory
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(
                f"mémoire procédurale indisponible : {exc}"
            ))
            return None

    async def cmd_memory(self, arg: str) -> None:
        parts = arg.split(maxsplit=1)
        sub = parts[0] if parts else ""
        rest = parts[1] if len(parts) > 1 else ""

        if sub == "stats":
            await self._stats()
        elif sub == "forget":
            await self._forget(rest)
        elif sub == "show":
            await self._show(rest)
        else:
            self.tui.append_rendered(render_system(
                "usage: /memory stats|forget <id>|show <id>"
            ))

    async def _stats(self) -> None:
        mem = self._get_memory()
        if mem is None:
            return
        try:
            stats = await mem.stats()
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
            return
        self.tui.append_rendered(render_system(
            f"mémoire procédurale : {stats.get('total', 0)} record(s), "
            f"{stats.get('corrupted_seen', 0)} corrompu(s)"
        ))

    async def _forget(self, record_id: str) -> None:
        if not record_id:
            self.tui.append_rendered(render_system(
                "usage: /memory forget <id>"
            ))
            return
        mem = self._get_memory()
        if mem is None:
            return
        try:
            await mem.forget(record_id)
            self.tui.append_rendered(render_system(
                f"record {record_id} supprimé"
            ))
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))

    async def _show(self, record_id: str) -> None:
        if not record_id:
            self.tui.append_rendered(render_system(
                "usage: /memory show <id>"
            ))
            return
        mem = self._get_memory()
        if mem is None:
            return
        try:
            record = await mem.get(record_id)
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
            return
        if record is None:
            self.tui.append_rendered(render_system(
                f"record {record_id} introuvable"
            ))
            return
        self.tui.append_rendered(render_system(
            f"record {record_id} :\n"
            f"  objective    : {record.objective}\n"
            f"  outcome      : {record.outcome}\n"
            f"  files_touched: {len(record.files_touched)}\n"
            f"  timestamp    : {record.timestamp}"
        ))
