# benchmarks/__init__.py

"""
Harnais de benchmark ForgeCode.

Trois modes :

1. **Simple** (`benchmarks/simple/`)
   Mesure les performances LLM sur des tâches atomiques
   (plan, code, review). Comparaison backend vs backend.

2. **Agentique** (`benchmarks/agentic/`) — à venir
   Mesure les workflows complets multi-agents
   (planner → coder → tester → debugger → reviewer).

3. **Classement** (`benchmarks/ranking/`) — à venir
   Agrège les métriques des deux modes en un score composite
   pondéré par profil (qualité, vitesse, économie, équilibré).

CLI global (à venir) :
    python -m benchmarks.run_all
"""

from __future__ import annotations

__all__: list[str] = []
