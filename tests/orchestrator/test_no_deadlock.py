# tests/orchestrator/test_no_deadlock.py

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from forgecode.agents.orchestrator.executor import execute_plan


class FakeArchitect:
    async def run(self, ctx: Any) -> dict[str, Any]:
        return {
            "success": True,
            "analysis": "Analysis completed",
        }


class FakeContext:
    def __init__(self, workspace_root: str) -> None:
        self.workspace_root = workspace_root
        self.user_input = "test"
        self.metadata: dict[str, Any] = {}
        self.last_result: Any = None


class FakeOrchestrator:
    """
    Orchestrateur minimal reproduisant le contrôle de parallélisme
    de AgentOrchestrator.

    Le sémaphore est volontairement limité à 1 afin de détecter
    toute ré-entrée de run_controlled().
    """

    def __init__(self) -> None:
        # --------------------------------------------------------------
        # Même configuration que le cas réel problématique :
        # max_parallel_agents = 1
        # --------------------------------------------------------------

        self.parallel_semaphore = asyncio.Semaphore(1)

        # ExecutionContext attend cet attribut.
        self.tools = {}

        # Le dispatcher/handler analysis attend ces agents.
        self.agents = {
            "architect": FakeArchitect(),
        }

    async def run_controlled(self, coro: Any) -> Any:
        """
        Reproduit AgentOrchestrator.run_controlled().

        Avec un Semaphore(1), un appel imbriqué à run_controlled()
        provoque volontairement un blocage.

        Exemple problématique :

            execute_plan
                ↓
            run_controlled
                ↓
            dispatcher.dispatch
                ↓
            run_controlled
                ↓
            handle_analysis
                ↓
            run_controlled
                ↓
            DEADLOCK
        """

        async with self.parallel_semaphore:
            return await coro


@pytest.mark.asyncio
async def test_analysis_step_does_not_deadlock(
    tmp_path: Path,
) -> None:
    """
    Régression du deadlock observé pendant l'exécution d'un step
    'analysis'.

    Le test doit atteindre réellement le handler analysis.

    Si run_controlled() est appelé de manière imbriquée alors que
    max_parallel_agents = 1, asyncio.wait_for() doit interrompre
    l'exécution après 2 secondes.

    Après correction de l'architecture, le test doit se terminer
    normalement.
    """

    # ------------------------------------------------------------------
    # WORKSPACE
    # ------------------------------------------------------------------

    workspace = tmp_path / "workspace"
    workspace.mkdir()

    (workspace / "hello.py").write_text(
        "def greet(name):\n"
        "    return 'Hello ' + name\n",
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # ORCHESTRATOR / CONTEXT
    # ------------------------------------------------------------------

    orch = FakeOrchestrator()
    ctx = FakeContext(str(workspace))

    # ------------------------------------------------------------------
    # PLAN
    # ------------------------------------------------------------------

    plan = {
        "goal": "Analyse test",
        "steps": [
            {
                "type": "analysis",
                "content": "Analyser la tâche",
            },
        ],
    }

    # ------------------------------------------------------------------
    # EXECUTION
    # ------------------------------------------------------------------

    # Le timeout est volontairement court.
    #
    # Avant correction :
    #
    #     execute_plan
    #       -> run_controlled
    #       -> dispatcher.dispatch
    #       -> run_controlled
    #       -> handle_analysis
    #       -> run_controlled
    #       -> DEADLOCK
    #
    # Après correction :
    #
    #     execute_plan
    #       -> dispatcher.dispatch
    #       -> handle_analysis
    #       -> architect.run
    #       -> SUCCESS
    #
    result, meta = await asyncio.wait_for(
        execute_plan(
            orch,
            plan,
            ctx,
        ),
        timeout=2.0,
    )

    # ------------------------------------------------------------------
    # ASSERTIONS
    # ------------------------------------------------------------------

    assert result is not None
    assert isinstance(meta, dict)

    assert ctx.last_result is not None

    assert (
        ctx.metadata
        .get("analysis", {})
        .get("step_content")
        == "Analyser la tâche"
    )
