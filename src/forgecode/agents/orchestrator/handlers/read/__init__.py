# agents/orchestrator/handlers/read/__init__.py

"""
Handler READ - Module modulaire.

Ce package décompose le handler READ en 7 modules :
    - constants         : Constantes
    - error_builder     : JSON d'erreur
    - args_extractor    : Extraction du path
    - tool_provider     : Récupération du tool
    - executor          : Exécution
    - result_formatter  : Formatage
    - handler           : Orchestrateur principal

Usage:
    from forgecode.agents.orchestrator.handlers.read import handle_read
"""

from .handler import handle_read


__all__ = ["handle_read"]
