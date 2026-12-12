# chat/tui/commands/model_cmds.py

"""Slash-commands modèle : /model list|current|use."""
from __future__ import annotations

from typing import Any

from forgecode.chat.tui.events.formatters import render_system


class ModelCommands:
    """Gestion des modèles LLM depuis la TUI."""

    def __init__(self, tui: Any) -> None:
        self.tui = tui
        self._model_manager: Any | None = None

    def _get_manager(self) -> Any | None:
        if self._model_manager is not None:
            return self._model_manager
        try:
            from forgecode.chat.tui.config import resolve_models_config
            from forgecode.models.core.bootstrap import load_models_from_config
            path = resolve_models_config()
            self._model_manager = load_models_from_config(str(path))
            return self._model_manager
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(
                f"model manager indisponible : {exc}"
            ))
            return None

    async def cmd_model(self, arg: str) -> None:
        parts = arg.split(maxsplit=1)
        sub = parts[0] if parts else ""
        rest = parts[1] if len(parts) > 1 else ""

        if sub == "list":
            await self._list()
        elif sub == "current":
            await self._current()
        elif sub == "use":
            await self._use(rest)
        else:
            self.tui.append_rendered(render_system(
                "usage: /model list|current|use <name>"
            ))

    async def _list(self) -> None:
        mgr = self._get_manager()
        if mgr is None:
            return
        try:
            models = mgr.list_models() if hasattr(mgr, "list_models") else []
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
            return
        if not models:
            self.tui.append_rendered(render_system("aucun modèle chargé"))
            return
        lines = ["Modèles disponibles :"]
        for m in models:
            lines.append(f"  · {m}")
        self.tui.append_rendered(render_system("\n".join(lines)))

    async def _current(self) -> None:
        mgr = self._get_manager()
        if mgr is None:
            return
        try:
            name = mgr.get_current()
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
            return
        self.tui.append_rendered(render_system(
            f"modèle courant : {name or '(aucun)'}"
        ))

    async def _use(self, name: str) -> None:
        if not name:
            self.tui.append_rendered(render_system(
                "usage: /model use <name>"
            ))
            return
        mgr = self._get_manager()
        if mgr is None:
            return
        try:
            mgr.set_current(name)
            self.tui.append_rendered(render_system(f"modèle → {name}"))
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
