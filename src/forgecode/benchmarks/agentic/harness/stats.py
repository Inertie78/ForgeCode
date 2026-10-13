# benchmarks/agentic/harness/stats.py

"""Helpers statistiques du harness."""

from __future__ import annotations

import statistics
from typing import Any, Callable


def _mean_or_zero(values: list[float]) -> float:
    """Moyenne ou 0.0 si la liste est vide."""
    return statistics.mean(values) if values else 0.0


def _mean_optional(values: list[Any]) -> float:
    """Moyenne en ignorant les None (retourne 0.0 si vide)."""
    filtered = [v for v in values if v is not None]
    return _mean_or_zero(filtered)


def _stdev_or_zero(values: list[float]) -> float:
    """Écart-type ou 0.0 si moins de 2 valeurs."""
    return statistics.stdev(values) if len(values) > 1 else 0.0


def _rate(items: list[Any], predicate: Callable[[Any], bool]) -> float:
    """Taux d'items satisfaisant le prédicat (0.0 si liste vide)."""
    if not items:
        return 0.0
    return sum(1 for x in items if predicate(x)) / len(items)


def _mean_attr(items: list[Any], attr: str) -> float:
    """Moyenne d'un attribut sur une liste d'objets."""
    return _mean_or_zero([getattr(x, attr) for x in items])
