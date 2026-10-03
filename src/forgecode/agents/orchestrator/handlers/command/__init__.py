# agents/orchestrator/handlers/command/__init__.py

"""
Handler COMMAND - Module modulaire.

Ce package décompose le handler COMMAND en 8 modules :
    - constants          : TOOL_CONFIGS + constantes
    - errors             : Messages d'erreur
    - args_extractor     : Extraction des args
    - args_configurator  : Application defaults + filtrage
    - args_validator     : Vérification des requis
    - tool_provider      : Récupération du tool
    - executor           : Exécution
    - handler            : Orchestrateur principal

Usage:
    from forgecode.agents.orchestrator.handlers.command import handle_command
"""

from .handler import handle_command


__all__ = ["handle_command"]
