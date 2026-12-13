# commands/adapters/__init__.py

# forgecode/commands/adapters/__init__.py

"""Adaptateurs de ``CommandContext`` pour les transports CLI et TUI.

Aucune dépendance framework : les renderers concrets (Typer, Rich,
Prompt Toolkit) sont injectés au moment du branchement (Étapes 3 et 4
du plan ADR-008). Le module ``forgecode.commands`` reste pur.
"""

from __future__ import annotations

from .cli import CliContext
from .tui import ChatTuiRenderer, TuiContext, TuiRenderer

__all__ = [
    "ChatTuiRenderer",
    "CliContext",
    "TuiContext",
    "TuiRenderer",
]
