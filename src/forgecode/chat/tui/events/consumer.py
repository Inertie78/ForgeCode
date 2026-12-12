# chat/tui/events/consumer.py

"""LoopConsumer — branche un AgentEventBus sur la TUI."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from forgecode.chat.tui.events.formatters import (
    render_escalated,
    render_evaluation,
    render_loop_completed,
    render_memory,
    render_patch,
    render_plan,
    render_step_completed,
    render_step_started,
    render_system,
)


@dataclass
class _SimpleResult:
    objective: str
    iterations: int
    final_satisfied: bool
    escalation_reason: str = ""


class LoopConsumer:
    """Abonne la TUI aux 10 événements LoopEventType du bus réel."""

    def __init__(self, tui: Any) -> None:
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
        self.tui.state.running = True
        self.tui.state.run_started_at = time.monotonic()
        self.tui.append_rendered(render_system(
            f"🤖 run démarré : {data.get('objective', '')}"
        ))

    def _on_plan(self, data: dict) -> None:
        from forgecode.core.planning.plan import plan_from_dict
        try:
            plan = plan_from_dict(data["plan"])
        except Exception:  # noqa: BLE001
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
        self.tui.state.running = False
        self.tui.append_rendered(render_escalated(
            data.get("reason", "?"),
            data.get("iterations", 0),
        ))

    def _on_completed(self, data: dict) -> None:
        from forgecode.core.agent.types import LoopResult
        from forgecode.core.planning.plan import plan_from_dict
        from forgecode.core.planning.evaluation import evaluation_from_dict

        self.tui.state.running = False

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
        except Exception:  # noqa: BLE001
            result = _SimpleResult(
                objective=result_dict.get("objective", ""),
                iterations=result_dict.get("iterations", 0),
                final_satisfied=result_dict.get("final_satisfied", False),
                escalation_reason=result_dict.get("escalation_reason", ""),
            )
        self.tui.append_rendered(render_loop_completed(result))
        self.tui.state.budget_used = result.iterations
        self.tui.app.invalidate()
