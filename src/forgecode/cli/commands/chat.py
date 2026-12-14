# cli/commands/chat.py

"""
Commande ``forge chat`` — chat interactif ForgeCode.

Refonte : la TUI remplace l'ancien chat Rich.
  - ``forge chat`` → TUI prompt_toolkit (scrollable, streaming)
  - ``forge chat --mock-llm`` → TUI avec LLM factice (dev/CI)
  - ``forge chat -p "..."`` → mode headless (one-shot)
  - ``forge chat --autonomous -p "..."`` → AutonomousLoop headless

D34.3-03 : flags ``--autonomous`` (AutonomousLoop) et ``--recall``.
D34.4-01 : flag ``--allow-unknown-files``.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import typer

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.orchestrator.config import OrchestratorConfig
from forgecode.core.config import get_settings
from forgecode.core.logger import LoggerManager
from forgecode.memory.manager import MemoryManager
from forgecode.models.core.bootstrap import load_models_from_config


# =============================================================================
# TUI — point d'entrée par défaut
# =============================================================================

def _run_tui(workspace: str = "workspace", mock: bool = False) -> None:
    """Lance la TUI ForgeCode (remplace l'ancien chat Rich)."""
    from forgecode.chat.tui.app import tui_chat
    asyncio.run(tui_chat(workspace_root=workspace, mock=mock))


# =============================================================================
# Headless autonome (one-shot)
# =============================================================================

def _run_async(coro):
    """Lance une coroutine même si un event loop existe déjà."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            return asyncio.ensure_future(coro)
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


def _resolve_models_config_path() -> Path:
    """Résout le chemin de config/models.json (CWD puis package)."""
    cwd_cfg = Path("config/models.json")
    if cwd_cfg.is_file():
        return cwd_cfg
    try:
        import forgecode
        pkg_root = Path(forgecode.__file__).resolve().parent.parent
        pkg_cfg = pkg_root / "config" / "models.json"
        if pkg_cfg.is_file():
            return pkg_cfg
    except Exception:  # noqa: BLE001
        pass
    raise FileNotFoundError(
        "config/models.json introuvable. Lance ForgeCode depuis la racine "
        "du projet, ou définis FORGECODE_CONFIG pour un chemin absolu."
    )


def _run_autonomous_once(
    objective: str,
    workspace: Path,
    enable_recall: bool,
    allow_unknown_files: bool = False,
) -> None:
    """Exécute ``run_autonomous`` en mode one-shot (D34.3-03)."""
    logger = LoggerManager.get_logger("forgecode.cli.chat")
    logger.info(
        "🤖 [cli] autonomous run objective=%r recall=%s allow_unknown_files=%s",
        objective[:80], enable_recall, allow_unknown_files,
    )

    models_config_path = _resolve_models_config_path()
    logger.info("🔍 Loading models from %s", models_config_path)
    model_manager = load_models_from_config(str(models_config_path))

    memory = MemoryManager().get_memory()

    config = OrchestratorConfig(
        llm=None,
        model_manager=model_manager,
        memory=memory,
        workspace_root=str(workspace),
        use_autonomous_planner=True,
        enable_procedural_memory=enable_recall,
        allow_unknown_files=allow_unknown_files,
    )
    orch = AgentOrchestrator(config=config)

    result = _run_async(orch.run_autonomous(objective, workspace))

    typer.echo("\n=== AutonomousLoop result ===")
    typer.echo(f"iterations        : {result.iterations}")
    typer.echo(f"final_satisfied   : {result.final_satisfied}")
    typer.echo(f"escalation_reason : {result.escalation_reason or '(none)'}")
    typer.echo(f"plan_history      : {len(result.plan_history)} plan(s)")
    typer.echo(
        f"evaluation_history: {len(result.evaluation_history)} éval(s)"
    )


# =============================================================================
# Commande ``forge chat``
# =============================================================================

def chat(
    auto: bool = typer.Option(
        False, "--auto",
        help="Mode ReAct autonome (déprécié).",
    ),
    autonomous: bool = typer.Option(
        False, "--autonomous",
        help="Utilise AutonomousLoop (headless one-shot).",
    ),
    recall: bool = typer.Option(
        False, "--recall",
        help="Active le recall procédural (SBERT ~400 MB).",
    ),
    allow_unknown_files: bool = typer.Option(
        False, "--allow-unknown-files",
        help="Autorise les objectifs ciblant des fichiers hors workspace.",
    ),
    objective: str | None = typer.Option(
        None, "-p", "--objective",
        help="Objectif one-shot (mode non-interactif).",
    ),
    mock_llm: bool = typer.Option(
        False, "--mock-llm",
        help="Lance la TUI avec un LLM factice (pas d'Ollama requis).",
    ),
    workspace: str = typer.Option(
        "workspace", "--workspace",
        help="Racine du workspace (défaut: workspace).",
    ),
) -> None:
    """Lance la TUI ForgeCode (ou le mode headless)."""
    settings = get_settings()
    logger = LoggerManager.get_logger("forgecode.cli.chat")
    logger.info(
        "🔍 Starting %s in %s mode",
        settings.app_name, settings.environment,
    )

    # 1. Mode autonome one-shot (headless)
    if autonomous:
        resolved_objective = objective
        if resolved_objective is None:
            resolved_objective = typer.prompt("Objective")
        assert resolved_objective is not None
        _run_autonomous_once(
            resolved_objective,
            Path.cwd(),
            recall,
            allow_unknown_files=allow_unknown_files,
        )
        return

    # 2. Mode one-shot avec -p (headless ReAct — non implémenté pour l'instant)
    if objective is not None:
        logger.error(
            "🚨 --objective sans --autonomous n'est pas encore supporté. "
            "Utilisez --autonomous -p \"...\"."
        )
        raise typer.Exit(code=1)

    # 3. TUI par défaut
    _run_tui(workspace=workspace, mock=mock_llm)
