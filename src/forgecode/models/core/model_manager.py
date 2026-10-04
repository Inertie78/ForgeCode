# models/core/model_manager.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from ..fallback.fallback_engine import FallbackEngine
from .base import LLMConfig
from .model_loader import ModelLoader
from .model_registry import ModelRegistry

logger = LoggerManager.get_logger(__name__)

# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

TIER_ORDER: dict[str, int] = {
    "system": 0,
    "core": 1,
    "heavy": 2,
    "ephemeral": 3,
}


class ModelManager:
    """
    Gestionnaire central des modèles ForgeCode.

    Responsabilités :
    - enregistrer les modèles ;
    - charger / décharger les modèles ;
    - sélectionner le modèle courant ;
    - sélectionner un modèle par rôle ;
    - gérer les fallbacks.

    Le ModelManager ne doit jamais accéder directement aux attributs
    privés de ModelRegistry.
    """

    def __init__(self) -> None:
        self.registry = ModelRegistry()
        self.loader = ModelLoader()
        self.fallback = FallbackEngine()

    # ------------------------------------------------------------------
    # REGISTRATION
    # ------------------------------------------------------------------

    def register(
        self,
        name: str,
        backend: str,
        config: LLMConfig,
        tier: str = "core",
        role: str = "general",
        extra: dict[str, Any] | None = None,
    ) -> None:
        """
        Enregistre un modèle dans le registre.
        """

        name = name.strip()
        backend = backend.strip()
        role = role.strip()

        if not name:
            raise ValueError("Model name cannot be empty.")

        if not backend:
            raise ValueError("Model backend cannot be empty.")

        if not role:
            raise ValueError("Model role cannot be empty.")

        if tier not in TIER_ORDER:
            raise ValueError(
                f"Unknown model tier '{tier}'. "
                f"Expected: {', '.join(TIER_ORDER)}"
            )

        self.registry.register(
            name=name,
            backend=backend,
            config=config,
            tier=tier,
            role=role,
            extra=extra,
        )

    # ------------------------------------------------------------------
    # LIST
    # ------------------------------------------------------------------

    def list_models(self) -> list[str]:
        """
        Retourne les noms des modèles enregistrés.
        """

        return self.registry.list()

    # ------------------------------------------------------------------
    # CURRENT MODEL
    # ------------------------------------------------------------------

    def set_current(self, name: str) -> None:
        """
        Définit le modèle courant.

        La vérification de l'existence est effectuée avant modification.
        """

        self.registry.get_entry(name)
        self.registry.set_current(name)

    def get_current(self) -> str | None:
        """
        Retourne le nom du modèle courant.
        """

        return self.registry.get_current_name()

    def get_current_entry(self) -> dict[str, Any] | None:
        """
        Retourne l'entrée du modèle courant.
        """

        name = self.registry.get_current_name()

        if name is None:
            return None

        return self.registry.get_entry(name)

    # ------------------------------------------------------------------
    # ACCESS
    # ------------------------------------------------------------------

    def get(self, name: str) -> Any:
        """
        Charge et retourne un modèle.

        Le modèle devient également le modèle courant.

        Politique mono-instance :
            Si un AUTRE modèle est actuellement chargé, il est
            déchargé AVANT de charger le nouveau.
        """

        entry = self.registry.get_entry(name)

        # Éviction du modèle précédent si différent
        prev_name = self.registry.get_current_name()
        if prev_name is not None and prev_name != name:
            try:
                prev_entry = self.registry.get_entry(prev_name)
                logger.info(
                    f"🔍 [ModelManager] Evicting '{prev_name}' "
                    f"before loading '{name}'"
                )
                self.loader.unload(prev_entry, prev_name)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    f"⚠️ [ModelManager] Failed to evict '{prev_name}': {exc}"
                )

        self.registry.set_current(name)
        return self.loader.load(entry, name)

    def get_entry(self, name: str) -> dict[str, Any]:
        """
        Retourne une entrée du registre sans exposer son stockage interne.
        """

        return self.registry.get_entry(name)

    # ------------------------------------------------------------------
    # ROLE SELECTION
    # ------------------------------------------------------------------

    def get_by_role(self, role: str) -> Any:
        """
        Sélectionne le meilleur modèle pour un rôle.

        Priorité :
        1. rôle correspondant ;
        2. tier le plus prioritaire ;
        3. ordre fourni par le registre.

        Si aucun modèle ne correspond :
        - log un WARNING explicite (rôle non configuré) ;
        - utilise le modèle courant ;
        - lève une erreur si aucun modèle courant n'existe.

        Important :
        on utilise uniquement l'API publique de ModelRegistry :
            registry.list()
            registry.get_entry()

        Aucun accès à `_registry` ou `items()`.
        """

        role = role.strip()

        if not role:
            raise ValueError("Model role cannot be empty.")

        candidates: list[tuple[str, dict[str, Any]]] = []

        for name in self.registry.list():
            try:
                entry = self.registry.get_entry(name)
            except Exception:  # noqa: BLE001
                # Une entrée devenue invalide ne doit pas empêcher la
                # sélection des autres modèles.
                continue

            if entry.get("role") == role:
                candidates.append((name, entry))

        # --------------------------------------------------------------
        # MODÈLE CORRESPONDANT
        # --------------------------------------------------------------

        if candidates:
            candidates.sort(
                key=lambda item: TIER_ORDER.get(
                    item[1].get("tier", "core"),
                    99,
                )
            )

            selected_name = candidates[0][0]

            return self.get(selected_name)

        # --------------------------------------------------------------
        # FALLBACK : MODÈLE COURANT + WARNING EXPLICITE
        # --------------------------------------------------------------

        current = self.registry.get_current_name()

        if current is None:
            raise RuntimeError(
                f"No model found for role '{role}' "
                "and no current model is configured."
            )

        logger.warning(
            "⚠️ [ModelManager] No model configured for role '%s'. "
            "Falling back to current model '%s'. "
            "Ajouter un modèle dédié dans config/models.json pour ce rôle.",
            role,
            current,
        )

        return self.get(current)

    def get_config_for_role(self, role: str) -> LLMConfig:
        """
        Retourne la LLMConfig associée à un rôle SANS charger le modèle.

        Utilisé par LazyLLM.build_request() pour construire des requêtes
        sans déclencher de chargement.

        Même logique de sélection que get_by_role() :
            1. rôle correspondant
            2. tier le plus prioritaire
            3. modèle courant en fallback (avec WARNING)
        """
        role = role.strip()

        if not role:
            raise ValueError("Model role cannot be empty.")

        try:
            current = self.registry.get_current_name()
        except RuntimeError:
            current = None

        candidates: list[tuple[str, dict[str, Any]]] = []
        for name in self.registry.list():
            try:
                entry = self.registry.get_entry(name)
            except Exception:  # noqa: BLE001
                continue
            if entry.get("role") == role:
                candidates.append((name, entry))

        if candidates:
            candidates.sort(
                key=lambda item: TIER_ORDER.get(
                    item[1].get("tier", "core"),
                    99,
                )
            )
            _name, entry = candidates[0]
        elif current is not None:
            logger.warning(
                "⚠️ [ModelManager] No config found for role '%s'. "
                "Falling back to current model '%s'. "
                "Ajouter un modèle dédié dans config/models.json pour ce rôle.",
                role,
                current,
            )
            entry = self.registry.get_entry(current)
        else:
            raise RuntimeError(
                f"No model found for role '{role}' "
                "and no current model is configured."
            )

        config = entry.get("config")
        if config is None:
            raise RuntimeError(
                f"Entry for role '{role}' has no config"
            )
        # Copie pour éviter les mutations partagées
        return config.model_copy()

    # ------------------------------------------------------------------
    # UNLOAD
    # ------------------------------------------------------------------

    def unload(self, name: str) -> None:
        """
        Décharge un modèle.
        """

        entry = self.registry.get_entry(name)
        self.loader.unload(entry, name)

    # ------------------------------------------------------------------
    # FALLBACK
    # ------------------------------------------------------------------

    def set_fallback(
        self,
        primary: str,
        fallback: str,
    ) -> None:
        """
        Configure le fallback d'un modèle.
        """

        self.registry.get_entry(primary)
        self.registry.get_entry(fallback)

        self.registry.set_fallback(
            primary,
            fallback,
        )

    async def safe_complete(
        self,
        name: str,
        request: Any,
    ) -> Any:
        """
        Exécute une requête avec gestion du fallback.
        """

        return await self.fallback.safe_complete(
            self.registry,
            self.loader,
            name,
            request,
        )
