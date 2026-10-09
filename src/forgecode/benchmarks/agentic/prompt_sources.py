# benchmarks/agentic/prompt_sources.py

"""
Sources de prompts pour le workflow LLM direct.

Une PromptSource résout le prompt système de chaque rôle du
workflow `planner → coder → tester → tester_fix → debugger →
reviewer`. Deux implémentations :

    - BenchPromptSource : prompts v4 du benchmark (roles.py)
    - ProdPromptSource  : prompts de production (prompts/autonomous/)

Le but : permettre le mode `llm-prod` (dette #8) où le workflow
est identique à `llm` mais les prompts viennent de la prod.

Design :
    - protocole minimal : une méthode par rôle
    - BenchPromptSource : simple délégation aux constantes de roles.py
    - ProdPromptSource : charge les .md via PromptLoader, avec
      fallback bench pour tester / tester_fix (pas d'équivalent prod)
    - pas de dépendance circulaire : ce module ne connaît que les
      constantes et PromptLoader
"""

from __future__ import annotations

from typing import Protocol

from forgecode.benchmarks.agentic.roles import (
    CODER_SYSTEM_PROMPT,
    DEBUGGER_SYSTEM_PROMPT,
    PLANNER_SYSTEM_PROMPT,
    REVIEWER_SYSTEM_PROMPT,
    TESTER_FIX_SYSTEM_PROMPT,
    TESTER_SYSTEM_PROMPT,
)


# ---------------------------------------------------------------------------
# PROTOCOLE
# ---------------------------------------------------------------------------


class PromptSource(Protocol):
    """Résout les prompts système par rôle."""

    def planner(self) -> str: ...
    def coder(self) -> str: ...
    def tester(self) -> str: ...
    def tester_fix(self) -> str: ...
    def debugger(self) -> str: ...
    def reviewer(self) -> str: ...


# ---------------------------------------------------------------------------
# BENCH (défaut, prompts v4)
# ---------------------------------------------------------------------------


class BenchPromptSource:
    """Prompts du benchmark (roles.py, v4)."""

    def planner(self) -> str:
        return PLANNER_SYSTEM_PROMPT

    def coder(self) -> str:
        return CODER_SYSTEM_PROMPT

    def tester(self) -> str:
        return TESTER_SYSTEM_PROMPT

    def tester_fix(self) -> str:
        return TESTER_FIX_SYSTEM_PROMPT

    def debugger(self) -> str:
        return DEBUGGER_SYSTEM_PROMPT

    def reviewer(self) -> str:
        return REVIEWER_SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# PROD (prompts/autonomous/*.md, avec fallback bench)
# ---------------------------------------------------------------------------

# Mapping rôle → fichier .md dans prompts/autonomous/
_PROD_FILES: dict[str, str] = {
    "planner": "planner_agent.md",
    "coder": "edit_agent.md",
    "debugger": "debugger_agent.md",
    "reviewer": "reviewer_agent.md",
}

# Rôles sans équivalent prod : fallback vers le bench
# (tester et tester_fix sont des inventions du bench,
#  ils n'existent pas dans le pipeline prod)
_FALLBACK_BENCH = BenchPromptSource()


class ProdPromptSource:
    """
    Prompts de production (prompts/autonomous/*.md).

    Les rôles planner, coder, debugger, reviewer sont chargés
    depuis la prod. Les rôles tester et tester_fix n'ont pas
    d'équivalent prod → fallback vers les prompts bench.
    """

    def __init__(self) -> None:
        # Import local pour éviter les cycles au chargement
        from forgecode.utils.prompts.loader import PromptLoader

        self._loader = PromptLoader()
        self._cache: dict[str, str] = {}

    def _load(self, role: str) -> str:
        """Charge un prompt prod depuis .md, avec cache."""
        if role in self._cache:
            return self._cache[role]

        filename = _PROD_FILES.get(role)
        if filename is None:
            # Pas d'équivalent prod → fallback bench
            return getattr(_FALLBACK_BENCH, role)()

        content = self._loader.load(filename)
        self._cache[role] = content
        return content

    def planner(self) -> str:
        return self._load("planner")

    def coder(self) -> str:
        return self._load("coder")

    def tester(self) -> str:
        # Pas d'équivalent prod → bench
        return TESTER_SYSTEM_PROMPT

    def tester_fix(self) -> str:
        # Pas d'équivalent prod → bench
        return TESTER_FIX_SYSTEM_PROMPT

    def debugger(self) -> str:
        return self._load("debugger")

    def reviewer(self) -> str:
        return self._load("reviewer")


__all__ = [
    "PromptSource",
    "BenchPromptSource",
    "ProdPromptSource",
]
