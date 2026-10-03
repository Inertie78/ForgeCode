# benchmarks/agentic/__init__.py

"""
Benchmark agentique ForgeCode.

Mesure les workflows complets multi-agents :
    - planner  → plan
    - coder    → code
    - tester   → tests
    - debugger → fix (si échec)
    - reviewer → validation

Deux modes :
    - workflow_llm  : appels LLM directs (contrôle total)
    - workflow_orch : via AgentOrchestrator (test du système complet)

Métriques :
    - turns         : nombre d'itérations
    - success_final : bool (code final passe les tests)
    - score_final   : score du code final (0.0 à 1.0)
    - total_time_s  : temps total
    - total_tokens  : tokens totaux
    - errors_found  : erreurs détectées
    - errors_fixed  : erreurs corrigées
    - false_positives : corrections inutiles

Tâches fournies (dans tasks/) :
    - fibonacci.json : écrire fibonacci + tests
    - bug_fix.json   : corriger un bug
    - refactor.json  : refactorer une fonction
    - feature.json   : ajouter une feature

API publique (à venir) :
    - workflow_llm.run_workflow(...)  → workflow LLM direct
    - workflow_orch.run_workflow(...) → workflow via orchestrateur
    - harness.run_benchmark(...)      → orchestration
    - scorer.score(...)               → qualité
    - report.render(...)              → rapport markdown
    - run.main()                      → CLI

Pour lancer (à venir) :
    python -m benchmarks.agentic.run
"""

from __future__ import annotations

__all__: list[str] = []
