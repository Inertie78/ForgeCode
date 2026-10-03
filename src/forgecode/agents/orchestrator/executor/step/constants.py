# agents/orchestrator/executor/step/constants.py

"""Constantes locales au sous-package step.

Ces constantes sont spécifiques à l'orchestration des steps
(step_type, clés de metadata liées au patch, workspace par défaut).
Elles complètent les constantes globales de l'executor
(agents/orchestrator/executor/constants.py).
"""

from __future__ import annotations


# Types de steps canoniques (utilisés pour la logique conditionnelle)
STEP_TYPE_REVIEW: str = "review"
STEP_TYPE_ANALYSIS: str = "analysis"

# Clé de metadata pour le patch en cours
PATCH_KEY: str = "patch"

# Racine de workspace par défaut (si ctx.workspace_root absent)
WORKSPACE_ROOT_DEFAULT: str = "."


__all__ = [
    "STEP_TYPE_REVIEW",
    "STEP_TYPE_ANALYSIS",
    "PATCH_KEY",
    "WORKSPACE_ROOT_DEFAULT",
]
