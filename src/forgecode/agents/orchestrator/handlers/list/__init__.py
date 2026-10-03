# agents/orchestrator/handlers/list/__init__.py

"""
Handler LIST - Module modulaire.

Ce package décompose le handler LIST en 7 modules :
    - constants         : Constantes
    - error_builder     : JSON d'erreur
    - args_extractor    : Extraction des args
    - tool_provider     : Récupération du tool
    - executor          : Exécution
    - result_formatter  : Formatage
    - handler           : Orchestrateur principal

Usage:
    from forgecode.agents.orchestrator.handlers.list import handle_list
"""

from .handler import handle_list


__all__ = ["handle_list"]
