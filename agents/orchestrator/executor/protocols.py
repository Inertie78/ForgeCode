# agents/orchestrator/executor/protocols.py

"""
Protocols utilisés par l'executor.

Permettent au type-checker de connaître l'interface
de l'orchestrateur et du debugger sans dépendre
des implémentations concrètes.
"""

from __future__ import annotations

from typing import Any, Awaitable, Protocol, TypeVar

T = TypeVar("T")


# ---------------------------------------------------------------------------
# ORCHESTRATOR
# ---------------------------------------------------------------------------

class OrchestratorProtocol(Protocol):
    """
    Interface minimale requise par l'executor.

    Permet au type-checker de connaître run_controlled()
    sans dépendre de l'implémentation concrète.
    """

    agents: Any

    async def run_controlled(
        self,
        coro: Awaitable[T],
    ) -> T:
        ...


# ---------------------------------------------------------------------------
# DEBUGGER
# ---------------------------------------------------------------------------

class DebuggerProtocol(Protocol):
    """
    Interface minimale attendue du DebuggerAgent.
    """

    def run(
        self,
        ctx: Any,
    ) -> Any:
        ...
