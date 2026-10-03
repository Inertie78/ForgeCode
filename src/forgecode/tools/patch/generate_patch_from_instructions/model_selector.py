# tools/patch/generate_patch_from_instructions/model_selector.py

from __future__ import annotations

from forgecode.core.logger import LoggerManager
from typing import Any

from forgecode.models.core.base import BaseLLM

from .constants import FALLBACK_MODEL_ROLES, PREFERRED_ROLE

logger = LoggerManager.get_logger(__name__)


def _get_model_by_role(model_manager: Any, role: str) -> BaseLLM | None:
    """
    Essaie de récupérer un modèle pour un rôle donné.

    Méthodes essayées :
        1. model_manager.get_by_role(role)
        2. Parcours de model_manager.models avec attribut .role
    """
    try:
        if hasattr(model_manager, "get_by_role"):
            model = model_manager.get_by_role(role)
            if model is not None:
                return model
    except Exception:
        pass

    try:
        if hasattr(model_manager, "models"):
            for _name, model in model_manager.models.items():
                if hasattr(model, "role") and model.role == role:
                    return model
    except Exception:
        pass

    return None


def _try_preferred_role(
    model_manager: Any,
    role: str,
) -> BaseLLM | None:
    """Essaie le rôle prioritaire et log en cas d'erreur."""
    try:
        model = _get_model_by_role(model_manager, role)
    except Exception as exc:
        logger.warning(
            "⚠️ [GeneratePatch] Failed to get %s model: %s",
            role,
            exc,
        )
        return None

    if model is not None:
        logger.info(
            "🔍 [GeneratePatch] Using %s model (forced priority)",
            role,
        )
    return model


def _try_fallback_roles(model_manager: Any) -> BaseLLM | None:
    """Essaie les rôles de fallback dans l'ordre."""
    for role in FALLBACK_MODEL_ROLES:
        model = _get_model_by_role(model_manager, role)
        if model is not None:
            logger.info(
                "🔍 [GeneratePatch] Found model for role '%s'",
                role,
            )
            return model
    return None


def _try_current_model(model_manager: Any) -> BaseLLM | None:
    """Essaie de récupérer le modèle courant."""
    try:
        current = model_manager.get_current()
        if current is not None:
            logger.info("🔍 [GeneratePatch] Using current model as fallback")
            return model_manager.get(current)
    except Exception:
        pass
    return None


def get_best_model_from_context(context: Any) -> BaseLLM | None:
    """
    Récupère le meilleur modèle disponible depuis le contexte.

    Ordre de priorité :
        1. Rôle "coding" (prioritaire)
        2. Rôles de fallback (architect, reasoning, general)
        3. Modèle courant
    """
    if context is None:
        return None

    model_manager = getattr(context, "model_manager", None)
    if model_manager is None:
        return None

    model = _try_preferred_role(model_manager, PREFERRED_ROLE)
    if model is not None:
        return model

    model = _try_fallback_roles(model_manager)
    if model is not None:
        return model

    return _try_current_model(model_manager)


def get_model_name(llm: Any) -> str:
    """Retourne un nom lisible pour un modèle."""
    try:
        if hasattr(llm, "model_name"):
            return llm.model_name
        if hasattr(llm, "name"):
            return llm.name
        return str(llm)[:50]
    except Exception:
        return "unknown"
