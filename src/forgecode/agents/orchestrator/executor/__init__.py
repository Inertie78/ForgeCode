# agents/orchestrator/executor/__init__.py

"""
Executor modulaire pour ForgeCode.

Ce package remplace l'ancien `executor.py` monolithique
par une architecture modulaire.

Architecture :
    - errors/         : détection d'erreur
    - snapshot/       : snapshot + rollback
    - debugger/       : gestion du debugger
    - review/         : gestion du review
    - test/           : gestion des tests
    - step/           : exécution des steps
    - verification/   : vérification de fix
    - failure/        : gestion des échecs
    - retry/          : boucle de retry
    - plan_runner.py  : point d'entrée execute_plan

Usage:
    from forgecode.agents.orchestrator.executor import execute_plan
"""

from .plan_runner import execute_plan


__all__ = ["execute_plan"]
