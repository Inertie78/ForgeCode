# commands/specs/files.py

"""Manifeste de la commande ``files``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.files import files_handler

COMMAND = Command(
    name="files",
    summary="Liste les fichiers du workspace",
    transports=frozenset({"tui"}),
    handler=files_handler,
)
