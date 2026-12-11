# scripts/proto_tui_b2.py

"""Proto TUI B.2 — rendu prompt_toolkit pur (sans Rich).

- Vrai AgentEventBus (start / publish_nowait / subscribe_loop / stop)
- Vrai AutonomousLoop.run() (boucle réelle)
- run_iteration monkey-patché (mock déterministe, pas de LLM réel)
- Vrai consumer TUI (subscribe_loop sur les 10 LoopEventType)
- Composer avec slash-commands
- Status bar dynamique, budget_used mis à jour par les vrais événements
- Rendu FormattedText pur, bordures ASCII calculées à la largeur réelle

Lance : python scripts/proto_tui_b2.py
"""
from __future__ import annotations

import asyncio
import contextlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
from wcwidth import wcswidth

# Permet d'importer forgecode sans pip install -e
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from prompt_toolkit import Application
from prompt_toolkit.application import get_app
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import HSplit, Layout, VSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.dimension import Dimension
from prompt_toolkit.styles import Style
from prompt_toolkit.formatted_text import (
    AnyFormattedText,
    FormattedText,
    StyleAndTextTuples,
)
from prompt_toolkit.layout.dimension import Dimension

# =============================================================================
# STYLE
# =============================================================================

STYLE = Style.from_dict({
    "transcript":     "bg:#1e1e1e #d4d4d4",
    "prompt":         "bg:#1e1e1e #ffffff",
    "hint":           "fg:#808080",
    "hint-alert":     "fg:#f0c000 bold",
    "statusbar":      "bg:#2d2d2d #ffffff",

    # Sémantique des blocs
    "user":           "fg:#4ec9b0 bold",
    "system":         "fg:#808080 italic",
    "border":         "fg:#606060",
    "border.plan":    "fg:#c586c0",
    "border.patch":   "fg:#569cd6",
    "border.success": "fg:#4ec9b0",
    "border.error":   "fg:#f48771",

    "title.plan":     "fg:#c586c0 bold",
    "title.patch":    "fg:#569cd6 bold",
    "title.success":  "fg:#4ec9b0 bold",
    "title.error":    "fg:#f48771 bold",

    "step.started":   "fg:#dcdcaa",
    "step.completed": "fg:#4ec9b0",
    "step.failed":    "fg:#f48771",
    "step.label":     "fg:#808080",

    "plan.header":    "fg:#c586c0 bold",
    "plan.row":       "fg:#d4d4d4",
    "plan.num":       "fg:#808080",
    "plan.type":      "fg:#c586c0",
    "plan.tool":      "fg:#569cd6",
    "plan.desc":      "fg:#d4d4d4",

    "result.ok":      "fg:#4ec9b0 bold",
    "result.fail":    "fg:#f48771 bold",
    "label":          "fg:#808080",
    "value":          "fg:#d4d4d4",
})


# =============================================================================
# HELPERS
# =============================================================================

def term_width() -> int:
    try:
        size = get_app().output.get_size()
        return max(40, size.columns - 4)  # -4 (marges + sécurité prompt_toolkit)
    except Exception:
        return 80

def _ft(items: list[tuple[str, str]]) -> FormattedText:
    """Caste une list[tuple[str,str]] en FormattedText (pour pyright)."""
    return FormattedText(cast(StyleAndTextTuples, items))

def _box_top(
    title: str,
    subtitle: str,
    border_style: str,
    title_style: str | None = None,
) -> list[tuple[str, str]]:
    w = term_width()
    title_part = f" {title} "
    sub_part = f" {subtitle} " if subtitle else ""
    ts = title_style or border_style

    # wcswidth calcule la VRAIE largeur à l'écran (les emojis comptent 2)
    len_title = wcswidth(title_part)
    len_sub = wcswidth(sub_part)

    # On calcule le nombre de tirets nécessaires pour arriver pile à w
    fill = max(0, w - 3 - len_title - len_sub)

    return [
        (border_style, "┌─"),
        (ts, title_part),
        (border_style, "─" * fill),
        (border_style, sub_part),
        (border_style, "┐"),
        ("", "\n"),
    ]

def _box_bottom(style: str) -> list[tuple[str, str]]:
    w = term_width()
    return [(style, "└" + "─" * (w - 2) + "┘"), ("", "\n")]

def _box_line(segments: list[tuple[str, str]], style: str) -> list[tuple[str, str]]:
    w = term_width()
    # On utilise wcswidth pour calculer la vraie largeur du contenu
    visible_len = sum(wcswidth(t) for _, t in segments)

    pad = max(0, w - 4 - visible_len)
    return [
        (style, "│ "),
        *segments,
        ("", " " * pad),
        (style, " │"),
        ("", "\n"),
    ]

def _separator() -> FormattedText:
    return FormattedText([
        ("class:border", "─" * term_width()),
        ("", "\n"),
    ])


# =============================================================================
# ÉTAT UI
# =============================================================================

@dataclass
class UIState:
    mode: str = "autonomous"
    budget_used: int = 0
    budget_max: int = 10
    memory_on: bool = False
    follow_on: bool = True
    pending_messages: int = 0
    last_result: str = ""


# =============================================================================
# RENDUS (tous en FormattedText)
# =============================================================================

def render_banner() -> FormattedText:
    title = "ForgeCode  ·  proto TUI B.2"
    sub = "tapez /help pour les commandes · Ctrl+C pour quitter"
    out: list[tuple[str, str]] = []
    out.extend(_box_top(title, "", "class:border.plan"))
    out.extend(_box_line([("class:value", sub)], "class:border.plan"))
    out.extend(_box_bottom("class:border.plan"))
    return _ft(out)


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


def render_evaluation(satisfied: bool, reason: str, confidence: float) -> FormattedText:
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

# =============================================================================
# WINDOWS
# =============================================================================

class TranscriptWindow:
    def __init__(self) -> None:
        self.buffer = Buffer(read_only=False)
        self.control = BufferControl(buffer=self.buffer, focusable=False)
        self.window = Window(
            content=self.control,
            style="class:transcript",
            wrap_lines=False,  # <--- Ça empêche le décalage des boîtes
        )

    def append_ft(self, ft: FormattedText) -> None:
        """Ajoute du FormattedText dans le buffer (converti en texte brut)."""
        items = cast(list[tuple[str, str]], list(ft))
        text = "".join(t for _, t in items)
        self.buffer.insert_text(text)
        self.buffer.cursor_position = len(self.buffer.text)

class ComposerWindow:
    def __init__(self, on_submit) -> None:
        self.buffer = Buffer(multiline=False)
        self.control = BufferControl(buffer=self.buffer)
        self.prompt_window = Window(
            FormattedTextControl([("class:hint", "> ")]),
            width=2,
            style="class:prompt",
        )
        self.field = Window(
            content=self.control,
            height=Dimension(min=1, max=1),
            style="class:prompt",
        )
        self.window = VSplit([self.prompt_window, self.field])
        self._on_submit = on_submit

    def submit(self) -> None:
        text = self.buffer.text.strip()
        self.buffer.text = ""
        if text:
            self._on_submit(text)


class StatusBar:
    def __init__(self, state: UIState) -> None:
        self.state = state
        self.control = FormattedTextControl(text=self._render)
        self.window = Window(self.control, height=1, style="class:statusbar")

    def _render(self) -> AnyFormattedText:
        s = self.state
        mode_style = {
            "react":      "fg:#4ec9b0 bold",
            "auto":       "fg:#dcdcaa bold",
            "autonomous": "fg:#c586c0 bold",
        }.get(s.mode, "fg:white bold")
        mem = "on" if s.memory_on else "off"
        mem_style = "fg:#4ec9b0 bold" if s.memory_on else "fg:#808080"
        follow = "ON" if s.follow_on else f"OFF (+{s.pending_messages})"
        follow_style = "fg:#4ec9b0 bold" if s.follow_on else "fg:#dcdcaa bold"
        return [
            ("class:statusbar", " "),
            (mode_style, f" {s.mode} "),
            ("class:statusbar", "  "),
            ("fg:#888888", "budget "),
            ("fg:white bold", f"{s.budget_used}/{s.budget_max}"),
            ("class:statusbar", "  ·  "),
            ("fg:#888888", "mémoire "),
            (mem_style, mem),
            ("class:statusbar", "  ·  "),
            ("fg:#888888", "follow "),
            (follow_style, follow),
            ("class:statusbar", "  ·  "),
            ("fg:#666666", "/help"),
        ]


# =============================================================================
# APP
# =============================================================================

class ChatTUI:
    def __init__(self) -> None:
        self.state = UIState()
        self.transcript = TranscriptWindow()
        self.composer = ComposerWindow(on_submit=self._handle_submit)
        self.status = StatusBar(self.state)
        self._first_block = True

        # Banner fixe en haut (3 lignes)
        self.banner_window = Window(
            FormattedTextControl(text=render_banner),
            height=3,
            width=Dimension(weight=1),  # <--- LIGNE À AJOUTER
            style="class:transcript",
        )

        root = HSplit([
            self.banner_window,
            self.transcript.window,
            self.status.window,
            self.composer.window,
        ])
        self.layout = Layout(root, focused_element=self.composer.field)
        self.app = Application(
            layout=self.layout,
            style=STYLE,
            full_screen=True,
            mouse_support=True,
            key_bindings=self._build_keys(),
        )

    def _build_keys(self) -> KeyBindings:
        kb = KeyBindings()

        @kb.add("c-c")
        def _(event: Any) -> None:
            event.app.exit()

        @kb.add("enter")
        def _(event: Any) -> None:
            self.composer.submit()

        @kb.add("pageup", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(-10)

        @kb.add("pagedown", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(+10)

        @kb.add("<scroll-up>", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(-3)

        @kb.add("<scroll-down>", eager=True)
        def _(event: Any) -> None:
            self._scroll_by(+3)

        return kb

    def _total_lines(self) -> int:
        return self.transcript.buffer.text.count("\n") + 1

    def _visible_height(self) -> int:
        info = self.transcript.window.render_info
        return info.window_height if info else 20

    def _content_height(self) -> int:
        info = self.transcript.window.render_info
        return info.content_height if info else self._total_lines()

    def _max_scroll(self) -> int:
        return max(0, self._content_height() - self._visible_height())

    def _scroll_by(self, delta: int) -> None:
        w = self.transcript.window
        max_scroll = self._max_scroll()
        current = w.vertical_scroll
        new_scroll = max(0, min(current + delta, max_scroll))
        w.vertical_scroll = new_scroll

        if new_scroll >= max_scroll:
            self.state.follow_on = True
            self.state.pending_messages = 0
        else:
            self.state.follow_on = False
        self.app.invalidate()

    def _scroll_to_bottom(self) -> None:
        self.transcript.window.vertical_scroll = self._max_scroll()

    def append_rendered(self, ft: FormattedText) -> None:
        if not self._first_block:
            self.transcript.append_ft(_separator())
        self._first_block = False
        self.transcript.append_ft(ft)
        if self.state.follow_on:
            self._scroll_to_bottom()
        else:
            self.state.pending_messages += 1
        self.app.invalidate()

    def _handle_submit(self, text: str) -> None:
        if text.startswith("/"):
            self._handle_slash(text)
        else:
            self.append_rendered(render_user(text))
            self.append_rendered(render_system("(pas de LLM dans ce proto)"))
            self.state.follow_on = True
            self.state.pending_messages = 0
            self.app.invalidate()

    def _handle_slash(self, text: str) -> None:
        parts = text[1:].split(maxsplit=1)
        cmd = parts[0]
        arg = parts[1] if len(parts) > 1 else ""

        if cmd == "help":
            self.append_rendered(render_system(
                "Commandes : /help · /status · /mode react|auto|autonomous · /budget <n>"
            ))
        elif cmd == "status":
            s = self.state
            self.append_rendered(render_system(
                f"mode={s.mode} budget={s.budget_used}/{s.budget_max} "
                f"mémoire={'on' if s.memory_on else 'off'} "
                f"follow={'ON' if s.follow_on else 'OFF'}"
            ))
        elif cmd == "mode" and arg in ("react", "auto", "autonomous"):
            self.state.mode = arg
            self.append_rendered(render_system(f"mode → {arg}"))
        elif cmd == "budget" and arg.isdigit():
            self.state.budget_max = int(arg)
            self.append_rendered(render_system(f"budget max → {arg}"))
        else:
            self.append_rendered(render_system(f"commande inconnue : /{cmd}"))
        self.app.invalidate()


# =============================================================================
# CONSUMER — branche le bus réel sur la TUI
# =============================================================================

class LoopConsumer:
    """Abonne la TUI aux 10 événements LoopEventType du bus réel."""

    def __init__(self, tui: ChatTUI) -> None:
        self.tui = tui

    def subscribe(self, bus: Any) -> None:
        from forgecode.core.events import LoopEventType
        bus.subscribe_loop(LoopEventType.LOOP_STARTED, self._on_started)
        bus.subscribe_loop(LoopEventType.PLAN_GENERATED, self._on_plan)
        bus.subscribe_loop(LoopEventType.PLAN_REVISED, self._on_plan_revised)
        bus.subscribe_loop(LoopEventType.STEP_STARTED, self._on_step_started)
        bus.subscribe_loop(LoopEventType.STEP_COMPLETED, self._on_step_completed)
        bus.subscribe_loop(LoopEventType.PATCH_PROPOSED, self._on_patch)
        bus.subscribe_loop(LoopEventType.EVALUATION_COMPLETED, self._on_evaluation)
        bus.subscribe_loop(LoopEventType.MEMORY_REMEMBERED, self._on_memory)
        bus.subscribe_loop(LoopEventType.LOOP_ESCALATED, self._on_escalated)
        bus.subscribe_loop(LoopEventType.LOOP_COMPLETED, self._on_completed)

    def _on_started(self, data: dict) -> None:
        self.tui.append_rendered(render_system(
            f"🤖 run démarré : {data.get('objective', '')}"
        ))

    def _on_plan(self, data: dict) -> None:
        from forgecode.core.planning.plan import plan_from_dict
        try:
            plan = plan_from_dict(data["plan"])
        except Exception:
            self.tui.append_rendered(render_system("(plan non reconstruit)"))
            return
        self.tui.append_rendered(render_plan(plan))

    def _on_plan_revised(self, data: dict) -> None:
        self.tui.append_rendered(render_system(
            f"↻ plan révisé (iteration {data.get('iteration', '?')}) : "
            f"{data.get('reason', '')}"
        ))

    def _on_step_started(self, data: dict) -> None:
        self.tui.append_rendered(render_step_started(
            data.get("step_id", 0),
            data.get("step_type", "?"),
            data.get("tool", "?"),
        ))

    def _on_step_completed(self, data: dict) -> None:
        self.tui.append_rendered(render_step_completed(
            data.get("step_id", 0),
            data.get("success", False),
        ))

    def _on_patch(self, data: dict) -> None:
        self.tui.append_rendered(render_patch(
            data.get("path", "?"),
            data.get("diff_summary", ""),
        ))

    def _on_evaluation(self, data: dict) -> None:
        self.tui.append_rendered(render_evaluation(
            data.get("satisfied", False),
            data.get("reason", ""),
            data.get("confidence", 0.0),
        ))

    def _on_memory(self, data: dict) -> None:
        self.tui.append_rendered(render_memory(data.get("record_id", "?")))

    def _on_escalated(self, data: dict) -> None:
        self.tui.append_rendered(render_escalated(
            data.get("reason", "?"),
            data.get("iterations", 0),
        ))

    def _on_completed(self, data: dict) -> None:
        from forgecode.core.agent.types import LoopResult
        from forgecode.core.planning.plan import plan_from_dict
        from forgecode.core.planning.evaluation import evaluation_from_dict

        result_dict = data.get("result", {})
        try:
            plans = tuple(
                plan_from_dict(p) for p in result_dict.get("plan_history", [])
            )
            evals = tuple(
                evaluation_from_dict(e)
                for e in result_dict.get("evaluation_history", [])
            )
            result = LoopResult(
                objective=result_dict.get("objective", ""),
                iterations=result_dict.get("iterations", 0),
                final_satisfied=result_dict.get("final_satisfied", False),
                plan_history=plans,
                evaluation_history=evals,
                escalation_reason=result_dict.get("escalation_reason", ""),
            )
        except Exception:
            result = _SimpleResult(
                objective=result_dict.get("objective", ""),
                iterations=result_dict.get("iterations", 0),
                final_satisfied=result_dict.get("final_satisfied", False),
                escalation_reason=result_dict.get("escalation_reason", ""),
            )
        self.tui.append_rendered(render_loop_completed(result))
        self.tui.state.budget_used = result.iterations
        self.tui.app.invalidate()


@dataclass
class _SimpleResult:
    objective: str
    iterations: int
    final_satisfied: bool
    escalation_reason: str = ""


# =============================================================================
# MOCK run_iteration
# =============================================================================

async def fake_run_iteration(orch: Any, ctx: Any, iteration: int, meta: dict) -> Any:
    """Mock déterministe de run_iteration."""
    import asyncio as _asyncio
    from forgecode.core.planning.plan import Plan, PlanStep
    from forgecode.core.planning.evaluation import EvaluationResult
    from forgecode.core.events import (
        PatchProposed,
        StepCompleted,
        StepStarted,
    )
    from forgecode.core.events.typed import emit_typed

    steps = (
        PlanStep(
            id=0, description="Écrire hello world",
            files=("workspace/hello.txt",), symbols=(),
            success_criteria="file exists",
            type="edit", tool="write_file", args={},
        ),
        PlanStep(
            id=1, description="Vérifier le contenu",
            files=("workspace/hello.txt",), symbols=(),
            success_criteria="content matches",
            type="test", tool="run_tests", args={},
        ),
        PlanStep(
            id=2, description="Terminer le plan",
            files=(), symbols=(),
            success_criteria="done",
            type="finish", tool="finish", args={},
        ),
    )
    plan = Plan(
        objective="create hello.txt",
        steps=steps,
        is_complete=True,
        rationale="one-shot",
    )

    for idx, step in enumerate(steps):
        await emit_typed(
            StepStarted(
                step_id=idx,
                step_type=step.type or "?",
                tool=step.tool or "?",
                description=step.description,
            ),
            orch.event_bus,
        )
        await _asyncio.sleep(0.2)
        await emit_typed(
            StepCompleted(step_id=idx, success=True, output_summary="ok"),
            orch.event_bus,
        )
        await _asyncio.sleep(0.15)

    await emit_typed(
        PatchProposed(
            path="workspace/hello.txt",
            diff_summary="+ hello world\n",
        ),
        orch.event_bus,
    )

    meta["plan"] = plan
    meta["evaluation"] = EvaluationResult(
        satisfied=True,
        reasons=("hello.txt contient 'hello world'",),
        confidence=0.95,
        examples_run=(),
    )

    return "return", ({"success": True}, meta)


# =============================================================================
# ORCHESTRATEUR MINIMAL
# =============================================================================

class MinimalOrchestrator:
    def __init__(self, bus: Any, workspace: Path) -> None:
        self.event_bus = bus
        self._workspace = workspace
        self.config = type("Cfg", (), {"use_autonomous_planner": False})()

    def build_autonomous_context(self, objective: str):
        from forgecode.agents.core.base_agent import AgentContext
        return AgentContext(
            user_input=objective,
            history=[],
            workspace_root=str(self._workspace),
            metadata={},
        )


# =============================================================================
# MAIN
# =============================================================================

def main() -> None:
    tui = ChatTUI()

    async def _main_async() -> None:
        from forgecode.agents.orchestrator.events.bus import AgentEventBus
        from forgecode.core.agent.autonomous_loop import AutonomousLoop
        from forgecode.core.agent.types import Budget
        from forgecode.core.planning.autonomous_planner import AutonomousPlanner
        from forgecode.core.planning.semantic_evaluator import SemanticEvaluator
        import forgecode.core.agent.autonomous_loop as al_mod

        # Cache les logs INFO pour ne pas casser l'affichage de la TUI
        import logging
        logging.getLogger("forgecode").setLevel(logging.WARNING)

        al_mod.run_iteration = fake_run_iteration

        bus = AgentEventBus()
        workspace = Path("workspace").resolve()
        workspace.mkdir(exist_ok=True)

        orch = MinimalOrchestrator(bus=bus, workspace=workspace)

        loop_obj = AutonomousLoop(
            planner=AutonomousPlanner(llm=None, memory=None, recall_k=3),  # type: ignore[arg-type]
            evaluator=SemanticEvaluator(llm=None),  # type: ignore[arg-type]
            memory=None,  # type: ignore[arg-type]
            orchestrator=orch,
            budget=Budget(max_iterations=3, max_seconds=60, max_tokens=10_000),
        )

        consumer = LoopConsumer(tui)
        consumer.subscribe(bus)

        bus.start()
        run_task = asyncio.create_task(
            loop_obj.run(
                "create hello.txt with content 'hello world'",
                workspace,
            )
        )

        try:
            await tui.app.run_async()
        finally:
            run_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await run_task
            await bus.stop()

    asyncio.run(_main_async())


if __name__ == "__main__":
    main()
