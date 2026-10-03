# agents/orchestrator/handlers/test/__init__.py

"""
Handler TEST - Module modulaire.

Ce package décompose le handler TEST en 7 modules :
    - constants       : Constantes partagées
    - errors          : Messages d'erreur
    - args_extractor  : Extraction des arguments
    - tool_provider   : Récupération du tool
    - executor        : Exécution
    - context_updater : Mise à jour contexte
    - handler         : Orchestrateur principal

Usage:
    from forgecode.agents.orchestrator.handlers.test import handle_test
"""

from .handler import handle_test


__all__ = ["handle_test"]
