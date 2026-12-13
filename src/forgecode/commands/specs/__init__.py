# commands/specs/__init__.py

"""Manifestes déclaratifs des commandes ForgeCode.

Chaque module expose une constante ``COMMAND: Command`` décrivant
une capacité (nom, résumé, transports, handler). Ces modules sont
**purement déclaratifs** : aucune logique métier, uniquement des
références vers les handlers de ``forgecode.commands.handlers``.
"""

from __future__ import annotations

from . import (
    budget,
    config,
    doctor,
    mode,
    sandbox,
    files,
    model,
    run,
    status,
    version,
)


__all__ = [
    "budget",
    "config",
    "doctor",
    "mode",
    "sandbox",
    "files",
    "model",
    "run",
    "status",
    "version",
]
