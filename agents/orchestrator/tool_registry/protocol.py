# agents/orchestrator/tool_registry/protocol.py

"""Protocol runtime minimal qu'un tool doit respecter."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ToolProtocol(Protocol):
    """Contrat runtime minimal : name, description, context."""

    name: str
    description: str
    context: Any


__all__ = ["ToolProtocol"]
