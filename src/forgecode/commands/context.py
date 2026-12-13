# commands/context.py

"""Abstraction du rendu côté transport (CLI vs TUI)."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CommandContext(Protocol):
    """Contrat minimal exposé aux handlers de commandes."""

    @property
    def state(self) -> Any:
        """État de la session (``UIState`` en TUI, ``None`` en CLI)."""
        ...

    def render(self, text: str) -> None:
        """Affiche ``text`` (markup transport-spécifique)."""
        ...

    async def confirm(self, prompt: str) -> bool:
        """Demande confirmation."""
        ...

    def is_interactive(self) -> bool:
        """``True`` en TUI, ``False`` en CLI."""
        ...

    async def run_objective(self, objective: str, mode: str) -> None:
        """Lance un run autonome (TUI only).

        Raises:
            NotImplementedError: en CLI (le CLI a ``forge chat -p``).
        """
        ...
