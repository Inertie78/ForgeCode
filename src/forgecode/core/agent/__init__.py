# core/agent/__init__.py
"""Core agent — AutonomousLoop, Budget, LoopResult."""

from __future__ import annotations

from typing import TYPE_CHECKING

from forgecode.core.agent.types import Budget, LoopResult

if TYPE_CHECKING:
    from forgecode.core.agent.autonomous_loop import AutonomousLoop

__all__ = ["AutonomousLoop", "Budget", "LoopResult"]


def __getattr__(name: str):
    """Lazy import d'AutonomousLoop pour casser l'import circulaire."""
    if name == "AutonomousLoop":
        from forgecode.core.agent.autonomous_loop import AutonomousLoop
        return AutonomousLoop
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
