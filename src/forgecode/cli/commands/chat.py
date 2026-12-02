# cli/commands/chat.py

"""
Commande ``forge chat`` — chat interactif ForgeCode.

D34.3-03 : ajout des flags ``--autonomous`` (AutonomousLoop) et
``--recall`` (mémoire procédurale). Les deux sont opt-in, rétrocompat
stricte avec l'existant.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.orchestrator.config import OrchestratorConfig
from forgecode.chat.runtime.chat_loop import interactive_chat
from forgecode.core.config import get_settings
from forgecode.core.logger import LoggerManager


def _run_async(coro):
    """Lance une coroutine même si un event loop existe déjà."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            return asyncio.ensure_future(coro)
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


def _run_autonomous_once(
    objective: str,
    workspace: Path,
    enable_recall: bool,
) -> None:
    """Exécute `run_autonomous` en mode one-shot (D34.3-03)."""
    logger = LoggerManager.get_logger("forgecode.cli.chat")
    logger.info(
        "🤖 [cli] autonomous run objective=%r recall=%s",
        objective[:80],
        enable_recall,
    )

    config = OrchestratorConfig(
        workspace_root=str(workspace),
        use_autonomous_planner=True,
        enable_procedural_memory=enable_recall,
    )
    orch = AgentOrchestrator(config=config)

    result = _run_async(orch.run_autonomous(objective, workspace))

    typer.echo("\n=== AutonomousLoop result ===")
    typer.echo(f"iterations        : {result.iterations}")
    typer.echo(f"final_satisfied   : {result.final_satisfied}")
    typer.echo(
        f"escalation_reason : {result.escalation_reason or '(none)'}"
    )
    typer.echo(f"plan_history      : {len(result.plan_history)} plan(s)")
    typer.echo(
        f"evaluation_history: {len(result.evaluation_history)} éval(s)"
    )


def chat(
    auto: bool = typer.Option(
        False, "--auto", help="Activer le mode autonome."
    ),
    autonomous: bool = typer.Option(
        False,
        "--autonomous",
        help="Utilise AutonomousLoop (plan → act → evaluate × N) — D34.3-03",
    ),
    recall: bool = typer.Option(
        False,
        "--recall",
        help="Active le recall procédural (SBERT ~400 MB) — D34.3-03",
    ),
    objective: str | None = typer.Option(
        None,
        "-p",
        "--objective",
        help="Objectif one-shot (mode non-interactif).",
    ),
) -> None:
    """Lance le chat interactif ForgeCode."""
    settings = get_settings()
    logger = LoggerManager.get_logger("forgecode.cli.chat")
    logger.info(f"🔍 Starting {settings.app_name} in {settings.environment} mode")

    # D34.3-03 : mode autonome one-shot
    if autonomous:
        resolved_objective = objective
        if resolved_objective is None:
            resolved_objective = typer.prompt("Objective")
        assert resolved_objective is not None  # narrowing pour Pylance
        _run_autonomous_once(resolved_objective, Path.cwd(), recall)
        return

    # Chemin ReAct existant (rétrocompat stricte)
    _run_async(interactive_chat(auto=auto))
