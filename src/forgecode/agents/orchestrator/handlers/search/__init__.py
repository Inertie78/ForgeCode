# agents/orchestrator/handlers/search/__init__.py

"""
Handler SEARCH - Module modulaire.

Ce package décompose le handler SEARCH en 6 modules :
    - constants       : Constantes partagées
    - error_builder   : Construction des messages d'erreur
    - args_extractor  : Extraction et validation des arguments
    - tool_provider   : Récupération du tool
    - executor        : Exécution de la recherche
    - result_formatter: Formatage du résultat
    - handler         : Orchestrateur principal

Usage:
    from forgecode.agents.orchestrator.handlers.search import handle_search
"""

from .handler import handle_search


__all__ = ["handle_search"]
