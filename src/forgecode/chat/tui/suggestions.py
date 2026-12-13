# chat/tui/suggestions.py

"""Génération de suggestions contextuelles (P2.2).

Basé sur ``ContextSnapshot``, génère une liste de ``(commande, description)``
pour la bannière TUI. Les suggestions prioritaires (tests en échec) sont
en tête.

ADR-033 : heuristiques basées sur le contexte.
"""

from __future__ import annotations

from forgecode.chat.tui.context import ContextSnapshot

#: Nombre maximum de suggestions affichées.
_MAX_SUGGESTIONS = 4


def suggest_from_context(
    ctx: ContextSnapshot,
    *,
    max_suggestions: int = _MAX_SUGGESTIONS,
) -> list[tuple[str, str]]:
    """Génère des suggestions basées sur le contexte.

    Args:
        ctx: Photo de l'environnement.
        max_suggestions: Nombre max de suggestions retournées.

    Returns:
        Liste de ``(commande, description)`` triée par priorité.
    """
    suggestions: list[tuple[str, str]] = []
    suggestions.extend(_suggest_tests(ctx))
    suggestions.extend(_suggest_git(ctx))
    suggestions.extend(_suggest_python(ctx))
    suggestions.extend(_suggest_memory(ctx))

    if not suggestions:
        suggestions = _fallback()

    return suggestions[:max_suggestions]


def _suggest_tests(ctx: ContextSnapshot) -> list[tuple[str, str]]:
    """Suggestions pour tests en échec (priorité max)."""
    if ctx.tests_failed <= 0:
        return []
    return [(
        '/run "corriger les tests qui échouent"',
        f"{ctx.tests_failed} test(s) en échec",
    )]


def _suggest_git(ctx: ContextSnapshot) -> list[tuple[str, str]]:
    """Suggestions pour git modifié."""
    if ctx.git_modified <= 0:
        return []
    return [(
        '/run "committer les changements"',
        f"{ctx.git_modified} fichier(s) modifié(s)",
    )]


def _suggest_python(ctx: ContextSnapshot) -> list[tuple[str, str]]:
    """Suggestions pour code Python."""
    count = ctx.workspace_languages.get("python", 0)
    if count <= 0:
        return []
    return [(
        '/run "refactorer le code Python"',
        f"{count} fichier(s) Python",
    )]


def _suggest_memory(ctx: ContextSnapshot) -> list[tuple[str, str]]:
    """Suggestions pour mémoire procédurale."""
    if ctx.memory_records <= 0:
        return []
    return [(
        "/memory procedural stats",
        f"{ctx.memory_records} record(s) procédural(aux)",
    )]


def _fallback() -> list[tuple[str, str]]:
    """Fallback si aucune suggestion contextuelle."""
    return [
        ("/files", "Lister les fichiers du workspace"),
        ("/model current", "Voir le modèle LLM actif"),
    ]
