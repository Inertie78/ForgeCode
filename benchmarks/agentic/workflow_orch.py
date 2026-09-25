# benchmarks/agentic/workflow_orch.py

"""
Workflow agentique via orchestrateur (à venir).

Ce mode lance AgentOrchestrator.handle_with_meta() et mesure
le workflow complet du système ForgeCode.

Avantages :
    - teste le système réel de bout en bout
    - reflète la config actuelle (models.json)
    - mesure l'impact des prompts de prod

Inconvénients :
    - dépend de la config (difficile de comparer)
    - plus lent (chargement des agents)
    - moins reproductible

Usage :
    orch = AgentOrchestrator(config=...)
    ctx = orch.context_factory.create(task)
    result, meta = await orch.handle_with_meta(ctx)
"""

from __future__ import annotations

__all__: list[str] = []
