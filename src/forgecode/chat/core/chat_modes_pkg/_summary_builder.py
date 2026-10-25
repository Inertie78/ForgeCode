# chat/core/chat_modes_pkg/_summary_builder.py

"""Construction du résumé structuré du dernier plan.

Responsabilité unique : construire le texte du résumé à partir
des métadonnées extraites (fichiers, tools, review, erreurs).

La logique d'extraction est dans ``_summary_extraction``.
"""

from __future__ import annotations

from typing import Any

from ._summary_extraction import (
    count_steps,
    extract_failure_details,
    extract_files_from_events,
    extract_review_verdict,
    extract_tools_from_events,
    get_plan_events,
)


# ---------------------------------------------------------------------------
# CONSTRUCTION DES LIGNES
# ---------------------------------------------------------------------------


def _build_summary_lines(
    header: str,
    files: list[str],
    tools: list[str],
    review_verdict: str | None,
    error_msg: str | None,
    rollback_done: bool,
    has_failure: bool,
) -> list[str]:
    """Construit les lignes du résumé (header + métadonnées).

    Args:
        header: Ligne d'en-tête (✅ ou ⚠️).
        files: Fichiers modifiés.
        tools: Tools utilisés.
        review_verdict: Verdict de review (ou None).
        error_msg: Message d'erreur (ou None).
        rollback_done: True si un rollback a été effectué.
        has_failure: True si le plan a échoué.

    Returns:
        Liste de lignes à afficher.
    """
    lines = [header]
    if files:
        lines.append(f"   Fichiers modifiés : {', '.join(files)}")
    if tools:
        lines.append(f"   Tools utilisés   : {', '.join(tools)}")
    if review_verdict:
        lines.append(f"   Review           : {review_verdict}")
    if has_failure:
        if error_msg:
            lines.append(f"   Échec            : {error_msg[:120]}")
        if rollback_done:
            lines.append("   Rollback         : effectué")
    return lines


# ---------------------------------------------------------------------------
# FALLBACK (bus absent ou vide)
# ---------------------------------------------------------------------------


def _fallback_summary(text: str) -> str:
    """Fallback quand le bus est vide ou absent.

    On ne peut pas construire un résumé détaillé, mais on affiche
    au moins un message informatif au lieu d'une bulle vide.

    Args:
        text: Texte brut retourné par l'orchestrateur.

    Returns:
        Le texte brut s'il est non vide, sinon un message générique.
    """
    if text and text.strip():
        return text.strip()
    return "Plan terminé (détails indisponibles — bus d'events vide)."


# ---------------------------------------------------------------------------
# DÉTECTION D'ÉCHEC
# ---------------------------------------------------------------------------


def _detect_failure(
    plan_events: list[Any],
    step_failed: int,
    rollback_done: bool,
) -> bool:
    """Détecte si le plan a échoué.

    Critères (par ordre de priorité) :
        1. Event ``plan_failed`` présent.
        2. ``rollback_done=True`` (un rollback implique TOUJOURS un
           échec — c'est le signal le plus fiable, car il est publié
           de façon synchrone avant le résumé).
        3. Au moins un ``step_failed`` détecté.

    Le critère ``rollback_done`` est crucial : à cause de la
    publication asynchrone (``publish_nowait`` → ``create_task``),
    ``step_failed`` peut ne pas être encore dans ``bus.history()``
    au moment où ``summarize_plan_result`` est appelé. Mais
    ``rollback_done`` est extrait des events déjà présents dans
    l'historique (le rollback est publié de façon synchrone par
    le rollbacker, qui fait ``await publish()`` directement).

    Args:
        plan_events: Events du plan.
        step_failed: Nombre de steps en échec (compté).
        rollback_done: True si un rollback a eu lieu.

    Returns:
        True si le plan a échoué.
    """
    if any(e.kind.value == "plan_failed" for e in plan_events):
        return True
    if rollback_done:
        return True
    if step_failed > 0:
        return True
    return False


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def summarize_plan_result(
    ctx: Any,
    user_input: str,
    text: str,
    orchestrator: Any | None = None,
) -> str:
    """Construit le résumé structuré du dernier plan.

    Priorité 1 : orchestrateur passé explicitement.
    Priorité 2 : ``ctx.orchestrator`` (fallback).
    Priorité 3 : fallback texte si bus absent/vide.

    Args:
        ctx: CLIContext.
        user_input: Demande originale de l'utilisateur.
        text: Texte brut retourné par l'orchestrateur (fallback).
        orchestrator: Orchestrateur utilisé (optionnel).

    Returns:
        Résumé structuré (str) — jamais None, jamais vide.
    """
    orch = orchestrator or getattr(ctx, "orchestrator", None)
    bus = getattr(orch, "event_bus", None)

    if bus is None:
        return _fallback_summary(text)

    events = bus.history()
    if not events:
        return _fallback_summary(text)

    plan_events = get_plan_events(events)
    if not plan_events:
        return _fallback_summary(text)

    # Comptage
    step_count, step_failed = count_steps(plan_events)

    # Métadonnées
    files = extract_files_from_events(plan_events)
    tools = extract_tools_from_events(plan_events)
    review_verdict = extract_review_verdict(
        plan_events, step_count, step_failed,
    )
    error_msg, rollback_done = extract_failure_details(plan_events)

    # Détection d'échec (renforcée par rollback_done)
    has_failure = _detect_failure(
        plan_events, step_failed, rollback_done,
    )

    # Header
    if has_failure:
        # Si step_failed == 0 mais rollback_done, on affiche
        # quand même un message clair (pas "0/0 étape(s)")
        if step_failed > 0 and step_count > 0:
            header = (
                f"⚠️ Plan échoué "
                f"({step_failed}/{step_count} étape(s) en échec)"
            )
        else:
            header = "⚠️ Plan échoué (rollback effectué)"
    else:
        header = f"✅ Plan exécuté en {step_count} étape(s)"

    lines = _build_summary_lines(
        header, files, tools, review_verdict,
        error_msg, rollback_done, has_failure,
    )
    return "\n".join(lines)


__all__ = ["summarize_plan_result"]
