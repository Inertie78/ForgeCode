# commands/__init__.py

"""Registre unifié de commandes ForgeCode (CLI + TUI)."""

from __future__ import annotations

from .command import Command, CommandHandler, Transport
from .context import CommandContext
from .registry import CommandRegistry


def build_default_registry() -> CommandRegistry:
    """Construit et retourne le registre par défaut."""
    from . import specs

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
        specs.summary,
        specs.help_command,
        specs.repo_map,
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
