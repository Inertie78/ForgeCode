# commands/__init__.py

"""Registre unifié de commandes ForgeCode (CLI + TUI).

Architecture (ADR-001 à ADR-013, voir ``docs/adr/``) :

    ``Command``          Manifeste déclaratif d'une capacité.
    ``CommandContext``   Protocol de rendu (implémenté par transport).
    ``CommandRegistry``  Index ``name -> Command`` avec alias.

Aucune dépendance à Typer, Rich ou Prompt Toolkit dans ce module :
il reste testable en isolation et transport-agnostique. Les adaptateurs
concrets vivent dans ``forgecode.commands.adapters``.
"""

from __future__ import annotations

from functools import cache

from .command import Command, CommandHandler, Transport
from .context import CommandContext
from .registry import CommandRegistry


@cache
def build_default_registry() -> CommandRegistry:
    """Construit et retourne le registre par défaut (singleton via cache).

    Enregistre les commandes déclarées dans ``specs/``.

    Returns:
        Le registre partagé du runtime.

    Note:
        ``build_default_registry.cache_clear()`` permet de reset en test.
    """
    from . import specs  # import tardif : évite le cycle au module-load

    reg = CommandRegistry()
    for module in (
        specs.version,
        specs.config,
        specs.sandbox,
        specs.doctor,
        specs.status,
        specs.mode,
        specs.budget,
        specs.files,
        specs.model,
        specs.run,
        specs.memory_procedural,
        specs.memory_long_term,
    ):
        reg.register(module.COMMAND)
    return reg


__all__ = [
    "Command",
    "CommandContext",
    "CommandHandler",
    "CommandRegistry",
    "Transport",
    "build_default_registry",
]
