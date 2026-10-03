# core/model_router.py

from __future__ import annotations
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


class ModelRouter:
    """
    Version minimale pour compatibilité avec les tests.
    - délègue simplement à model_manager.get_by_role(role)
    - fallback propre si aucun modèle ne correspond
    """

    def __init__(self, model_manager):
        self.model_manager = model_manager

    def for_role(self, role: str):
        """
        Retourne le modèle associé à un rôle.
        Si aucun modèle ne correspond → fallback sur le modèle courant.
        """
        if self.model_manager is None:
            logger.warning("⚠️ [ModelRouter] No model_manager available")
            return None

        # Rôle absent ou None → fallback direct
        if not role:
            logger.info("🔍 [ModelRouter] No role provided → using current model")
            return self.model_manager.get(self.model_manager.get_current())

        # Compatibilité totale avec FakeModelManager
        if hasattr(self.model_manager, "get_by_role"):
            model = self.model_manager.get_by_role(role)
            if model is not None:
                return model

            logger.warning(f"⚠️ [ModelRouter] No model found for role '{role}'. "
                           f"Using current model instead.")
            return self.model_manager.get(self.model_manager.get_current())

        # Fallback éventuel
        if hasattr(self.model_manager, "get"):
            logger.warning(f"⚠️ [ModelRouter] model_manager has no get_by_role(). "
                           f"Using get('{role}') as fallback.")
            return self.model_manager.get(role)

        logger.error("🚨 [ModelRouter] No valid method to retrieve model")
        return None
