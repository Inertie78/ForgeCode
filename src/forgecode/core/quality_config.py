# core/quality_config.py

"""
Configuration du quality gate ForgeCode.

Alimente le reviewer (via patch_pipeline) avec les seuils
de qualité appliqués après chaque patch :

    - pylint   : score minimum acceptable
    - xenon    : rang de complexité maximale
    - tests    : obligation de passer
    - mode     : off / warn / strict

Source de configuration :
    - variables d'environnement préfixées FORGECODE_QUALITY_
    - fichier .env (comme le reste de ForgeCode)

Défauts (si rien n'est configuré) :
    mode="warn", pylint_min_score=10.0, xenon_max_rank="B",
    require_tests_pass=True

Pourquoi "warn" par défaut ?
    - Ne casse aucune session existante
    - Permet le déploiement progressif du quality gate
    - Le mode "strict" est activé explicitement (bench, CI)
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from .constants import DEFAULT_ENV_FILE


# Alias public pour la clarté du code appelant
QualityMode = Literal["off", "warn", "strict"]


class QualityGateConfig(BaseSettings):
    """
    Configuration du quality gate.

    Toutes les valeurs sont surchargeables via des variables
    d'environnement préfixées `FORGECODE_QUALITY_`.
    """

    model_config = SettingsConfigDict(
        env_file=DEFAULT_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_prefix="FORGECODE_QUALITY_",
    )

    # ------------------------------------------------------------------
    # Comportement global
    # ------------------------------------------------------------------

    mode: QualityMode = Field(
        default="warn",
        description=(
            "Comportement du quality gate : "
            "'off' (désactivé), 'warn' (log seulement), "
            "'strict' (rejette le patch si échec)."
        ),
    )

    # ------------------------------------------------------------------
    # Seuils pylint / xenon
    # ------------------------------------------------------------------

    pylint_min_score: float = Field(
        default=10.0,
        ge=0.0,
        le=10.0,
        description="Score pylint minimum (0-10) requis.",
    )

    xenon_max_rank: str = Field(
        default="B",
        pattern=r"^[A-F]$",
        description=(
            "Rang de complexité cyclomatique maximal accepté "
            "pour un bloc individuel (A-F)."
        ),
    )

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------

    require_tests_pass: bool = Field(
        default=True,
        description=(
            "Si True, le quality gate exige que run_tests retourne "
            "success=True."
        ),
    )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @property
    def enabled(self) -> bool:
        """True si le gate n'est pas en mode 'off'."""
        return self.mode != "off"

    @property
    def strict(self) -> bool:
        """True si le gate est en mode bloquant."""
        return self.mode == "strict"


@lru_cache(maxsize=1)
def get_quality_config() -> QualityGateConfig:
    """
    Retourne la configuration du quality gate.

    Mise en cache via `lru_cache` (comme les Settings globaux) :
    la config ne change pas en cours de run.

    Pour forcer un rechargement (tests, changement d'env) :
        get_quality_config.cache_clear()
    """
    return QualityGateConfig()


__all__ = [
    "QualityGateConfig",
    "QualityMode",
    "get_quality_config",
]
