# agents/specialized/planner/context/failure_history.py

"""
Construction de l'historique des échecs.

Responsabilité unique : construire un texte décrivant
les tentatives précédentes qui ont échoué.

Découpage :
    - build_failure_history       : point d'entrée
    - _from_orchestrator          : source de vérité
    - _from_ctx_data              : fallback
    - _build_context_from_history : formatage
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

MAX_RECENT_HISTORY: int = 3

HEADER: str = "\n\n## PREVIOUS ATTEMPTS (FAILED)\n"
INTRO: str = (
    "The following plans have already been attempted and failed. "
    "DO NOT repeat them.\n\n"
)
OUTRO: str = (
    "Based on these failures, propose a DIFFERENT plan "
    "that addresses the issues.\n"
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_failure_history(
    ctx: Any,
    logger: Any,
) -> str:
    """
    Construit l'historique des échecs depuis le contexte
    ou l'orchestrateur.

    Ordre de résolution :
        1. ctx.orchestrator (source de vérité)
        2. ctx.data["failure_history"]

    Args:
        ctx: AgentContext (peut être None)
        logger: Logger pour debug

    Returns:
        Texte formaté ou chaîne vide
    """
    logger.debug("🔧 _build_failure_history CALLED")

    if ctx is None:
        logger.warning("⚠️ ctx is None - returning empty")
        return ""

    # 1. Orchestrateur (source de vérité)
    orchestrator_result = _from_orchestrator(ctx, logger)

    if orchestrator_result is not None:
        return orchestrator_result

    # 2. Fallback : ctx.data
    return _from_ctx_data(ctx, logger)


# ---------------------------------------------------------------------------
# HELPERS - ORCHESTRATOR
# ---------------------------------------------------------------------------

def _from_orchestrator(
    ctx: Any,
    logger: Any,
) -> str | None:
    """
    Tente de récupérer l'historique depuis l'orchestrateur.

    Returns:
        Texte formaté, chaîne vide, ou None (pas d'orchestrateur)
    """
    if not hasattr(ctx, "orchestrator"):
        return None

    orch = ctx.orchestrator
    logger.debug("🔧 orch = %s", orch)

    if orch is None:
        return None

    # Méthode 1 : get_failure_context
    context_result = _try_get_failure_context(orch, logger)

    if context_result is not None:
        return context_result

    # Méthode 2 : get_failure_history
    history_result = _try_get_failure_history(orch, logger)

    if history_result is not None:
        return history_result

    return None


def _try_get_failure_context(
    orch: Any,
    logger: Any,
) -> str | None:
    """Tente orch.get_failure_context()."""
    if not hasattr(orch, "get_failure_context"):
        return None

    failure_context = orch.get_failure_context()

    if not failure_context:
        return None

    preview = failure_context[:100]
    logger.debug(
        "🔧 Using orchestrator failure_context: %s...",
        preview,
    )

    return failure_context


def _try_get_failure_history(
    orch: Any,
    logger: Any,
) -> str | None:
    """Tente orch.get_failure_history()."""
    if not hasattr(orch, "get_failure_history"):
        return None

    history = orch.get_failure_history()
    logger.debug("🔧 history from orch = %s", history)

    if not history:
        return None

    return _build_context_from_history(history)


# ---------------------------------------------------------------------------
# HELPERS - CTX DATA
# ---------------------------------------------------------------------------

def _from_ctx_data(
    ctx: Any,
    logger: Any,
) -> str:
    """Récupère l'historique depuis ctx.data."""
    if not hasattr(ctx, "data") or ctx.data is None:
        logger.warning(
            "⚠️ ctx.data is None or missing - returning empty"
        )
        return ""

    logger.warning(
        "⚠️ ctx.data keys: %s",
        ctx.data.keys() if ctx.data else "EMPTY",
    )

    history = ctx.data.get("failure_history", [])

    logger.debug("🔧 history length: %d", len(history))
    logger.debug("🔧 history content: %s", history)

    if not history:
        return ""

    return _build_context_from_history(history)


# ---------------------------------------------------------------------------
# HELPERS - FORMATTING
# ---------------------------------------------------------------------------

def _build_context_from_history(
    history: list[Any],
) -> str:
    """
    Construit le texte formaté depuis une liste d'historique.

    Args:
        history: Liste des tentatives échouées

    Returns:
        Texte formaté
    """
    recent_history = history[-MAX_RECENT_HISTORY:]

    parts = [HEADER, INTRO]

    for i, entry in enumerate(recent_history, 1):
        parts.append(_format_history_entry(i, entry))

    parts.append(OUTRO)

    return "".join(parts)


def _format_history_entry(
    index: int,
    entry: Any,
) -> str:
    """
    Formate une entrée d'historique.

    Args:
        index: Numéro de la tentative (1-indexed)
        entry: Entrée d'historique (dict)

    Returns:
        Texte formaté
    """
    if not isinstance(entry, dict):
        return f"### Attempt {index}\n- Unknown entry\n\n"

    lines = [f"### Attempt {index}\n"]

    # Plan
    plan = entry.get("plan")
    if plan:
        lines.append(f"- Plan: {plan}\n")

    # Error
    error = entry.get("error", "Unknown error")
    lines.append(f"- Error: {error}\n")

    # Issues
    issues = entry.get("issues")
    if issues:
        issues_str = ", ".join(str(i) for i in issues)
        lines.append(f"- Issues: {issues_str}\n")

    lines.append("\n")

    return "".join(lines)
