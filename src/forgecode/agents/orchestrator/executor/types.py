# agents/orchestrator/executor/types.py

"""
Types partagés pour les handlers et runners de l'executor.

Un `RunControlled` peut être :
    - un callable qui exécute une coroutine sous contrôle du parallélisme
    - None quand le sémaphore est DÉJÀ tenu par le dispatcher
      (dans ce cas, l'appelant doit exécuter la coroutine directement)

Voir la docstring de base.AgentOrchestrator.run_controlled pour
la règle architecturale (un seul niveau d'acquisition).
"""

from __future__ import annotations

from typing import Any, Awaitable, Callable, Optional, TypeVar

T = TypeVar("T")

# Alias documenté : None = sémaphore déjà tenu par l'appelant
RunControlled = Optional[Callable[[Any, Awaitable[T]], Awaitable[T]]]

__all__ = ["RunControlled"]
