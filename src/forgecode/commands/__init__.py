# commands/__init__.py

"""Registre unifié de commandes ForgeCode (CLI + TUI)."""

from __future__ import annotations

from collections.abc import Callable

from .command import Command, CommandHandler, Transport
from .context import CommandContext
from .registry import CommandRegistry


def build_default_registry(
    launch_tui: Callable[[], None] | None = None,
) -> CommandRegistry:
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
    ):
        reg.register(module.COMMAND)

    if launch_tui is not None:
        reg.register(specs.chat.build_command(launch_tui))

    return reg


__all__ = [
    "Command",
    "CommandContext",
    "CommandHandler",
    "CommandRegistry",
    "Transport",
    "build_default_registry",
]
