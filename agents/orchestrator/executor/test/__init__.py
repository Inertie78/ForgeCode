# agents/orchestrator/executor/test/__init__.py

"""
Gestion des tests.

Exports:
    - handle_test_step : traite le retour d'un test
"""

from .handler import handle_test_step


__all__ = ["handle_test_step"]
