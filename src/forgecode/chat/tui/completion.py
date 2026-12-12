# chat/tui/completion.py

"""Autocomplétion des slash-commands pour la TUI."""
from __future__ import annotations

from prompt_toolkit.completion import Completer, Completion


class SlashCompleter(Completer):
    """Complète les entrées « /... » dans le composer.

    Exemples :
        /h    → /help
        /mo   → /mode, /model
        /model l → /model list
    """

    COMMANDS: tuple[str, ...] = (
        "/help",
        "/status",
        "/mode react",
        "/mode auto",
        "/mode autonomous",
        "/budget",
        "/run",
        "/model list",
        "/model current",
        "/model use",
        "/files",
        "/memory stats",
        "/memory forget",
        "/memory show",
        "/sandbox",
        "/quit",
        "/exit",
    )

    def get_completions(self, document, complete_event):  # noqa: ARG002 — protocole Completer
        """Yield les complétions pour le texte avant curseur."""
        text = document.text_before_cursor
        if not text.startswith("/"):
            return
        for cmd in self.COMMANDS:
            if cmd.startswith(text):
                yield Completion(cmd, start_position=-len(text))
