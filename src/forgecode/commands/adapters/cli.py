# commands/adapters/cli.py

"""Adaptateur ``CommandContext`` pour le transport CLI (one-shot)."""

from __future__ import annotations

from collections.abc import Callable


class CliContext:
    """``CommandContext`` pour le CLI.

    Args:
        echo: Fonction d'affichage. ``print`` par défaut. Peut être
            remplacée par ``typer.echo``, ``rich.print``, ou un fake
            de test pour capturer la sortie.
    """

    __slots__ = ("_echo",)

    def __init__(self, *, echo: Callable[[str], None] = print) -> None:
        self._echo = echo

    @property
    def state(self) -> None:
        """Pas d'état en CLI one-shot."""
        return None

    def render(self, text: str) -> None:
        """Affiche ``text`` via la fonction injectée."""
        self._echo(text)

    async def confirm(self, prompt: str) -> bool:  # noqa: ARG002
        """En CLI one-shot, retourne toujours ``True``."""
        return True

    def is_interactive(self) -> bool:
        """Toujours ``False`` : le CLI est one-shot."""
        return False

    async def run_objective(self, objective: str, mode: str) -> None:  # noqa: ARG002
        """``run`` est TUI-only (ADR-016).

        Le CLI a ``forge chat -p \"...\" --autonomous`` pour l'équivalent.
        """
        raise NotImplementedError(
            "run est TUI-only. Utilisez 'forge chat -p \"...\" --autonomous' "
            "pour un run one-shot en CLI."
        )
