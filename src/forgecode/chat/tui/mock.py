# chat/tui/mock.py

"""Implémentations factices pour la TUI sans LLM réel.

Utilisé par :
  - les tests (FakeLLM déterministe)
  - le flag CLI ``forge chat --mock-llm`` (dev sans Ollama)

Contient :
  - FakeLLM : planner/evaluator canned
  - FakeMemory : pas de ChromaDB/SBERT
  - MinimalOrchestrator : juste ce qu'AutonomousLoop attend
  - fake_run_iteration : mock du bridge, émet les vrais événements
  - run_fake_loop : lance un run autonome complet avec un objectif factice
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any


class FakeMemory:
    """Mémoire procédurale canned, pas de ChromaDB/SBERT."""

    def __init__(self) -> None:
        self.records: list = []

    async def remember(self, record: Any) -> None:
        self.records.append(record)

    async def recall(self, objective: str, k: int = 3) -> list:
        return []

    async def stats(self) -> dict[str, int]:
        return {"total": len(self.records), "corrupted_seen": 0}


class MinimalOrchestrator:
    """Orchestrateur minimal pour AutonomousLoop.run.

    AutonomousLoop appelle :
      - self._orchestrator.build_autonomous_context(objective)
      - self._orchestrator.event_bus (pour emit_typed)
    """

    def __init__(self, bus: Any, workspace: Path) -> None:
        self.event_bus = bus
        self._workspace = workspace
        self.config = type("Cfg", (), {"use_autonomous_planner": False})()

    def build_autonomous_context(self, objective: str) -> Any:
        from forgecode.agents.core.base_agent import AgentContext
        return AgentContext(
            user_input=objective,
            history=[],
            workspace_root=str(self._workspace),
            metadata={},
        )


async def fake_run_iteration(
    orch: Any, ctx: Any, iteration: int, meta: dict,
) -> Any:
    """Mock déterministe de run_iteration.

    Émet les événements StepStarted / StepCompleted / PatchProposed
    via emit_typed, comme le vrai iteration.py instrumenté.
    """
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
        await asyncio.sleep(0.2)
        await emit_typed(
            StepCompleted(step_id=idx, success=True, output_summary="ok"),
            orch.event_bus,
        )
        await asyncio.sleep(0.15)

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


async def run_fake_loop(
    bus: Any,
    workspace: Path,
    objective: str = "create hello.txt with content 'hello world'",
) -> Any:
    """Lance un run autonome factice sur le bus fourni.

    Utilisé par ``forge chat --mock-llm`` : la TUI se lance normalement,
    le bus émet de vrais événements, mais la boucle est déterministe
    et rapide (pas de LLM).

    Args:
        bus: AgentEventBus réel (démarré par l'appelant).
        workspace: racine du workspace.
        objective: objectif affiché (le fake est le même quel que soit
            l'objectif, mais il est mémorisé dans LoopStarted).

    Returns:
        Le LoopResult.
    """
    import forgecode.core.agent.autonomous_loop as al_mod
    from forgecode.core.agent.autonomous_loop import AutonomousLoop
    from forgecode.core.agent.types import Budget
    from forgecode.core.planning.autonomous_planner import AutonomousPlanner
    from forgecode.core.planning.semantic_evaluator import SemanticEvaluator

    # Monkey-patch AVANT d'instancier AutonomousLoop
    al_mod.run_iteration = fake_run_iteration

    orch = MinimalOrchestrator(bus=bus, workspace=workspace)
    loop_obj = AutonomousLoop(
        planner=AutonomousPlanner(llm=None, memory=None, recall_k=3),  # type: ignore[arg-type]
        evaluator=SemanticEvaluator(llm=None),  # type: ignore[arg-type]
        memory=None,  # type: ignore[arg-type]
        orchestrator=orch,
        budget=Budget(max_iterations=3, max_seconds=60, max_tokens=10_000),
    )
    return await loop_obj.run(objective, workspace)
