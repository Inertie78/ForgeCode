# benchmarks/agentic/workflow_llm.py

"""
Workflow agentique LLM direct (à venir).

Contrairement à workflow_orch, ce mode court-circuite
l'orchestrateur et appelle directement les LLM avec des
prompts spécialisés par rôle.

Avantages :
    - contrôle total sur les prompts
    - reproductible
    - comparaison pure entre modèles

Étapes :
    1. planner  : génère un plan
    2. coder    : écrit le code selon le plan
    3. tester   : écrit les tests
    4. exécuter : sandbox
    5. si échec : debugger → fix → retour 4
    6. reviewer : validation finale
"""

from __future__ import annotations

__all__: list[str] = []
