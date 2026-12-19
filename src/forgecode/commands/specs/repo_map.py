# commands/specs/repo_map.py

"""Manifeste de la commande ``repo-map``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.repo_map import repo_map_handler

COMMAND = Command(
    name="repo-map",
    summary=(
        "Génère une Repo Map compacte du projet, pondérée par "
        "centralité (--format, --budget, --output)"
    ),
    transports=frozenset({"cli"}),
    handler=repo_map_handler,
)
