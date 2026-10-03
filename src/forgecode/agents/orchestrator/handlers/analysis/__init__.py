# agents/orchestrator/handlers/analysis/__init__.py

"""
Handler ANALYSIS - Module modulaire.

Ce package décompose le handler ANALYSIS en 7 modules :
    - constants          : Constantes partagées
    - errors             : Messages d'erreur
    - step_validator     : Validation du step
    - agent_provider     : Récupération de l'agent
    - context_builder    : Préparation du contexte
    - contract_validator : Validation du retour
    - handler            : Orchestrateur principal

Usage:
    from forgecode.agents.orchestrator.handlers.analysis import handle_analysis
"""

from .handler import handle_analysis


__all__ = ["handle_analysis"]
