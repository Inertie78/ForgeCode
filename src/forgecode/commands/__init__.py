# commands/__init__.py

"""Registre unifié de commandes ForgeCode (CLI + TUI).

Architecture (ADR-001 à ADR-008, voir ``docs/adr/``) :

    ``Command``          Manifeste déclaratif d'une capacité.
    ``CommandContext``   Protocol de rendu (implémenté par transport).
    ``CommandRegistry``  Index ``name -> Command`` avec alias.

Aucune dépendance à Typer, Rich ou Prompt Toolkit dans ce module :
il reste testable en isolation et transport-agnostique. Les adaptateurs
concrets vivent dans ``forgecode.commands.adapters``.
"""

from __future__ import annotations

from .command import Command, CommandHandler, Transport
from .context import CommandContext
from .registry import CommandRegistry
from . import handlers, specs  # noqa: F401  (déclenche l'enregistrement)

__all__ = [
    "Command",
    "CommandContext",
    "CommandHandler",
    "CommandRegistry",
    "Transport",
    "handlers",
    "specs",
]
