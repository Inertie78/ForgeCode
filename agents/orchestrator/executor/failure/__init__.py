# agents/orchestrator/executor/failure/__init__.py

"""
Gestion des échecs d'édition.

Exports:
    - handle_edit_failure : traite un échec d'édition
                            (rollback + arrêt immédiat)
"""

from .edit_failure import handle_edit_failure


__all__ = ["handle_edit_failure"]
