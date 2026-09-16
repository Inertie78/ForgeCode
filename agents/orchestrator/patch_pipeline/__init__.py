# agents/orchestrator/patch_pipeline/__init__.py

"""
Package patch_pipeline.

Pipeline de gestion des patches :
    1. Résolution du chemin cible
    2. Validation de la cible
    3. Récupération des tools
    4. Backup du fichier
    5. Génération du patch (via LLM)
    6. Stockage du patch dans le contexte
    7. Application du patch
    8. Génération du diff
    9. Review strict
   10. Décision (accept / reject + rollback)
"""

from .pipeline import PatchPipeline

__all__ = ["PatchPipeline"]
