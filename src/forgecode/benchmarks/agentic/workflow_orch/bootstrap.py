# benchmarks/agentic/workflow_orch/bootstrap.py

"""Construction de l'AgentOrchestrator prêt à l'emploi."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from forgecode.models.core.bootstrap import load_models_from_config
from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.orchestrator.config import OrchestratorConfig

from .constants import DEFAULT_MODELS_CONFIG


def build_orchestrator(
    models_config_path: Path = DEFAULT_MODELS_CONFIG,
    workspace_root: Optional[Path] = None,
) -> Any:
    """
    Construit un AgentOrchestrator prêt à l'emploi.

    IMPORTANT : ne charge AUCUN LLM eager. Le `llm=` n'est
    volontairement PAS passé au config, pour que l'orchestrateur
    utilise des LazyLLM (chargement à la demande) et évite les
    segfaults liés aux évictions mono-instance.

    Args:
        models_config_path : chemin de config/models.json
        workspace_root     : racine du workspace (None → "workspace")

    Returns:
        AgentOrchestrator configuré.

    Raises:
        RuntimeError : si aucun modèle courant n'est configuré.
    """
    manager = load_models_from_config(str(models_config_path))

    current_name = manager.get_current()
    if not current_name:
        raise RuntimeError(
            f"No current model configured in {models_config_path}. "
            "Check the config file."
        )

    config = OrchestratorConfig(
        llm=None,   # ← NE PAS charger eager : LazyLLM le fera
        model_manager=manager,
        workspace_root=str(workspace_root) if workspace_root else "workspace",
    )
    return AgentOrchestrator(config=config)
