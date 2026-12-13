# commands/specs/__init__.py

"""Manifestes déclaratifs des commandes ForgeCode.

Chaque module expose une constante ``COMMAND: Command`` décrivant
une capacité (nom, résumé, transports, handler). Ces modules sont
**purement déclaratifs** : aucune logique métier, uniquement des
références vers les handlers de ``forgecode.commands.handlers``.

L'import de ce package expose les sous-modules ``version``, ``config``,
``sandbox`` ; l'enregistrement dans le registre est déclenché
explicitement par ``build_default_registry()``.
"""

from __future__ import annotations

from . import config, doctor, sandbox, version


__all__ = [
    "config",
    "sandbox",
    "version",
    "config",
    "doctor",
    "sandbox",
    "version",
]
