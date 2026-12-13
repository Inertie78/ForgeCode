# commands/specs/doctor.py

"""Manifeste de la commande ``doctor``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.doctor import doctor_handler

COMMAND = Command(
    name="doctor",
    summary="Diagnostique l'environnement (--json pour JSON)",
    transports=frozenset({"cli"}),  # CLI only
    handler=doctor_handler,
)
