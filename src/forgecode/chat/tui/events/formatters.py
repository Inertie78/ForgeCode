# chat/tui/events/formatters.py

"""Rendus FormattedText pour chaque type de bloc de la TUI.

Fonctions pures : prennent les données d'un événement (dict ou modèle)
et retournent un FormattedText prêt à être affiché dans le transcript.
"""
from __future__ import annotations

from typing import Any

from prompt_toolkit.formatted_text import FormattedText

from forgecode.chat.tui.layout.status_bar import UIState

from forgecode.chat.tui.context import ContextSnapshot

from forgecode.chat.tui.styles import (
    _box_bottom,
    _box_line,
    _box_top,
    _ft,
)


def render_banner(
    state: UIState | None = None,
    context: ContextSnapshot | None = None,
) -> FormattedText:
    """Bannière avec suggestions contextuelles (P2).

    Args:
        state: État de la TUI.
        context: Contexte (workspace, git, tests, mémoire). Si ``None``,
            utilise les suggestions statiques (rétrocompat).
    """
    title = "ForgeCode  ·  TUI"
    out: list[tuple[str, str]] = []

    if state is None:
        sub = "tapez /help pour les commandes · Ctrl+C pour quitter"
        out.extend(_box_top(title, "", "class:border.plan"))
        out.extend(_box_line([("class:value", sub)], "class:border.plan"))
        out.extend(_box_bottom("class:border.plan"))
        return _ft(out)

    lines: list[list[tuple[str, str]]] = [
        [("class:value", "tapez /help pour la liste complète.")],
        [],
        [("class:system", "Suggestions pour démarrer :")],
    ]
    for cmd, desc in _suggest(state, context):
        lines.append([
            ("class:command", f"  {cmd:<24}"),
            ("class:value", desc),
        ])
    lines.append([])
    lines.append([
        ("class:system", f"Mode : {state.mode}"),
        ("class:value", f"    Budget : {state.budget_used}/{state.budget_max}"),
    ])

    # Ligne git si contexte disponible
    if context is not None and context.git_branch is not None:
        git_line = f"Git : {context.git_branch}"
        if context.git_modified > 0:
            git_line += f" ({context.git_modified} modifié(s))"
        lines.append([("class:system", git_line)])

    out.extend(_box_top(title, "", "class:border.plan"))
    for line in lines:
        out.extend(_box_line(line, "class:border.plan"))
    out.extend(_box_bottom("class:border.plan"))
    return _ft(out)


def _suggest(
    state: UIState,
    context: ContextSnapshot | None,
) -> list[tuple[str, str]]:
    """Suggestions (contextuelles si contexte, sinon statiques)."""
    if context is not None:
        from forgecode.chat.tui.suggestions import suggest_from_context
        return suggest_from_context(context)
    # Fallback statique (rétrocompat P1)
    return _suggest_static(state)


def _suggest_static(state: UIState) -> list[tuple[str, str]]:
    """Suggestions statiques (P1)."""
    suggestions: list[tuple[str, str]] = [
        ("/files", "Lister les fichiers du workspace"),
        ("/model current", "Voir le modèle LLM actif"),
    ]
    if state.mode == "autonomous":
        suggestions.append(("/run <objectif>", "Lancer un objectif"))
        suggestions.append(("/mode react", "Basculer en mode ReAct"))
    else:
        suggestions.append(("/mode autonomous", "Basculer en mode autonome"))
        suggestions.append(("/run <objectif>", "Lancer un objectif"))
    if state.memory_on:
        suggestions.append(("/memory stats", "Voir la mémoire procédurale"))
    return suggestions[:4]


def _suggest_commands(state: UIState) -> list[tuple[str, str]]:
    """Retourne 3-4 suggestions basées sur l'état de la TUI.

    Heuristiques :
    - ``/files`` et ``/model current`` : toujours utiles
    - ``/run`` et ``/mode`` : selon le mode courant
    - ``/memory stats`` : si ``memory_on`` est True
    """
    suggestions: list[tuple[str, str]] = [
        ("/files", "Lister les fichiers du workspace"),
        ("/model current", "Voir le modèle LLM actif"),
    ]
    if state.mode == "autonomous":
        suggestions.append(("/run <objectif>", "Lancer un objectif"))
        suggestions.append(("/mode react", "Basculer en mode ReAct"))
    else:
        suggestions.append(("/mode autonomous", "Basculer en mode autonome"))
        suggestions.append(("/run <objectif>", "Lancer un objectif"))
    if state.memory_on:
        suggestions.append(("/memory stats", "Voir la mémoire procédurale"))
    return suggestions[:4]


def render_user(text: str) -> FormattedText:
    return _ft([
        ("class:user", "\n▶ VOUS\n"),
        ("class:value", f"{text}\n"),
    ])


def render_system(text: str) -> FormattedText:
    return _ft([
        ("class:system", f"· {text}\n"),
    ])


def render_plan(plan: Any) -> FormattedText:
    objective = getattr(plan, "objective", "")
    steps = getattr(plan, "steps", ())
    title = f"📋 PLAN · {objective}"
    subtitle = f"{len(steps)} steps"

    out: list[tuple[str, str]] = []
    out.extend(_box_top(title, subtitle, "class:border.plan", "class:title.plan"))
    for idx, step in enumerate(steps, 1):
        segments = [
            ("class:plan.num", f"{idx:>2}  "),
            ("class:plan.type", f"{str(getattr(step, 'type', '?') or '?'):<9} "),
            ("class:plan.tool", f"{str(getattr(step, 'tool', '?') or '?'):<14} "),
            ("class:plan.desc", str(getattr(step, "description", ""))),
        ]
        out.extend(_box_line(segments, "class:border.plan"))
    out.extend(_box_bottom("class:border.plan"))
    return _ft(out)


def render_step_started(step_id: int, step_type: str, tool: str) -> FormattedText:
    return _ft([
        ("class:step.started", f"  ⏵ STEP {step_id + 1}  "),
        ("class:plan.type", f"{step_type}"),
        ("class:step.label", " · "),
        ("class:plan.tool", f"{tool}\n"),
    ])


def render_step_completed(step_id: int, success: bool) -> FormattedText:
    if success:
        icon, label, cls = "✓", "ok", "class:step.completed"
    else:
        icon, label, cls = "✗", "ÉCHEC", "class:step.failed"
    return _ft([
        (cls, f"  {icon} "),
        ("class:step.label", f"STEP {step_id + 1}  "),
        (cls, f"{label}\n"),
    ])


def render_patch(path: str, diff: str) -> FormattedText:
    title = f"📝 PATCH · {path}"
    body = diff[:500] + ("…" if len(diff) > 500 else "")

    out: list[tuple[str, str]] = []
    out.extend(_box_top(title, "", "class:border.patch", "class:title.patch"))
    for line in body.splitlines():
        out.extend(_box_line([("class:value", line)], "class:border.patch"))
    out.extend(_box_bottom("class:border.patch"))
    return _ft(out)


def render_evaluation(
    satisfied: bool, reason: str, confidence: float,
) -> FormattedText:
    if satisfied:
        border, title_cls, label = (
            "class:border.success", "class:title.success", "✓ SATISFAIT",
        )
        label_cls = "class:result.ok"
    else:
        border, title_cls, label = (
            "class:border.error", "class:title.error", "✗ NON SATISFAIT",
        )
        label_cls = "class:result.fail"

    out: list[tuple[str, str]] = []
    out.extend(_box_top("🔎 ÉVALUATION", "", border, title_cls))
    out.extend(_box_line([
        (label_cls, label),
        ("class:label", f"   confiance {confidence:.2f}"),
    ], border))
    for line in reason.splitlines():
        out.extend(_box_line([("class:value", line)], border))
    out.extend(_box_bottom(border))
    return _ft(out)


def render_memory(record_id: str) -> FormattedText:
    return _ft([
        ("class:system", "  🧠 mémoire · "),
        ("class:plan.tool", f"{record_id}\n"),
    ])


def render_loop_completed(result: Any) -> FormattedText:
    sat = getattr(result, "final_satisfied", False)
    iters = getattr(result, "iterations", 0)
    reason = getattr(result, "escalation_reason", "") or "—"

    if sat:
        border, title_cls, label, label_cls = (
            "class:border.success", "class:title.success",
            "✓ RUN TERMINÉ", "class:result.ok",
        )
    else:
        border, title_cls, label, label_cls = (
            "class:border.error", "class:title.error",
            "✗ RUN ÉCHOUÉ", "class:result.fail",
        )

    out: list[tuple[str, str]] = []
    out.extend(_box_top("🏁 RÉSULTAT", "", border, title_cls))
    out.extend(_box_line([(label_cls, label)], border))
    out.extend(_box_line([
        ("class:label", "itérations : "),
        ("class:value", str(iters)),
    ], border))
    out.extend(_box_line([
        ("class:label", "raison     : "),
        ("class:value", reason),
    ], border))
    out.extend(_box_bottom(border))
    return _ft(out)


def render_escalated(reason: str, iterations: int) -> FormattedText:
    out: list[tuple[str, str]] = []
    out.extend(_box_top("🚨 ESCALADE", "", "class:border.error", "class:title.error"))
    out.extend(_box_line([
        ("class:result.fail", "✗ ESCALADE"),
        ("class:label", f"   après {iterations} itérations"),
    ], "class:border.error"))
    for line in reason.splitlines():
        out.extend(_box_line([("class:value", line)], "class:border.error"))
    out.extend(_box_bottom("class:border.error"))
    return _ft(out)
