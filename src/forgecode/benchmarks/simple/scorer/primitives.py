# benchmarks/simple/scorer/primitives.py

"""Helpers bas niveau (moyenne, mots-clés)."""

from __future__ import annotations


def _mean(bools: list[bool]) -> float:
    """Moyenne de booléens → float dans [0.0, 1.0]. 0.0 si liste vide."""
    if not bools:
        return 0.0
    return sum(1 for b in bools if b) / len(bools)


def _contains_any(text: str, keywords: list[str]) -> bool:
    """True si au moins un mot-clé est présent (case-insensitive)."""
    if not isinstance(text, str):
        return False
    lower = text.lower()
    return any(kw.lower() in lower for kw in keywords)
