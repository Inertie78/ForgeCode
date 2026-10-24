# agents/orchestrator/handlers/patch/pipeline_factory.py

"""
Création du PatchPipeline.

Responsabilité unique : construire un PatchPipeline configuré.
"""

from __future__ import annotations

from typing import Any

from forgecode.agents.orchestrator.patch_pipeline import PatchPipeline


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_patch_pipeline(
    orch: Any,
    reviewer_strict_agent: Any,
    backup_manager: Any,
) -> PatchPipeline:
    """
    Construit un PatchPipeline.

    Args:
        orch: Orchestrateur (fournit tools et min_score)
        reviewer_strict_agent: Agent reviewer strict
        backup_manager: Gestionnaire de backup

    Returns:
        PatchPipeline configuré
    """
    # `orch.tools` peut être un dict (tool_dict) ou un ToolRegistry
    # selon le contexte. On résout les deux cas :
    # - `tool_registry` : objet avec .execute() (pour quality gate)
    # - `tools_dict` : dict {name: tool} (pour get_tools)
    tool_registry = orch.tools
    tools_dict = (
        tool_registry.tools
        if hasattr(tool_registry, "tools")
        else tool_registry
    )

    return PatchPipeline(
        tools=tools_dict,
        reviewer_strict=reviewer_strict_agent,
        min_score=orch.min_score,
        backup_manager=backup_manager,
        tool_registry=tool_registry,
    )
