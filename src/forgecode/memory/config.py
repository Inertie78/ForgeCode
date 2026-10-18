# memory/config.py

"""Configuration de la mémoire long-terme ForgeCode.

Chargée depuis ``config/memory.json`` (si présent), avec fallback sur
les défauts du code. Pattern identique à ``ranking/config.py``
(dataclass frozen + ``__post_init__`` + loader cached).

Décisions structurantes (voir ``docs/suivi/bloc_7/journal.md``) :

- **D-CONFIG-1** : pas de flag ``enabled`` / ``disabled_by_user``.
  L'activation est déterminée au runtime par ``MemoryStatus`` (chantier
  ultérieur), pas par la configuration. Un utilisateur qui ne veut pas
  de mémoire désinstalle les dépendances ; un test injecte
  ``retriever=None``.
- **D-CONFIG-2** : ``vector_store_path`` par défaut = XDG data dir
  (``platformdirs.user_data_dir("forgecode") / "memory"``). Pas sous
  ``PROJECT_ROOT`` (survit à ``rm -rf`` / ``git clean -fdx``). Pas
  synchronisé (Chroma n'est pas multi-process safe).
- **D-CONFIG-3** : seuls les chemins absolus et ``~`` sont acceptés
  pour ``vector_store_path``. Un chemin relatif lève ``ValueError``
  claire — le défaut qui « marche depuis /tmp mais pas depuis le
  repo » est un anti-pattern.
- ``max_events`` est un **seuil d'alerte**, pas un cap de suppression.
  La purge est une opération CLI explicite (``forge memory prune``).
- ``ttl_days = None`` par défaut → aucune expiration silencieuse.
"""

from __future__ import annotations

import json
import logging
import warnings
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import platformdirs

_logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# DEFAULTS (résolus, immuables)
# ----------------------------------------------------------------------

_DEFAULT_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"


def _default_store_path() -> Path:
    """Chemin par défaut XDG pour la persistance mémoire.

    Calculé à chaque appel (pas une constante de module) pour que
    ``XDG_DATA_HOME`` soit respecté même s'il change entre process.
    """
    return Path(platformdirs.user_data_dir("forgecode")) / "memory"


# ----------------------------------------------------------------------
# EXCEPTION
# ----------------------------------------------------------------------


class MemoryConfigError(ValueError):
    """Erreur de configuration mémoire (chemin invalide, valeur aberrante)."""


# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------


@dataclass(frozen=True)
class MemoryConfig:
    """Configuration de la mémoire long-terme.

    Toutes les valeurs ont un défaut sûr. Une config invalide retombe
    sur le défaut correspondant avec un WARNING (L4 : résilient).

    Exception : ``vector_store_path`` relatif lève ``MemoryConfigError``
    (fail-fast volontaire, D-CONFIG-3). On ne devine pas où l'utilisateur
    voulait stocker ses données.
    """

    # ------------------------------------------------------------------
    # Embeddings
    # ------------------------------------------------------------------

    embedding_model: str = _DEFAULT_EMBEDDING_MODEL
    """Nom du modèle sentence-transformers."""

    embedding_device: str = "cpu"
    """Device d'inférence (``cpu``, ``cuda``, ``mps``)."""

    embedding_normalize: bool = True
    """Normalise les vecteurs en norme L2 (cosinus direct via dot)."""

    embedding_local_files_only: bool = True
    """Empêche tout appel réseau à HuggingFace au chargement."""

    # ------------------------------------------------------------------
    # Vector store
    # ------------------------------------------------------------------

    vector_store_path: Path = field(default_factory=_default_store_path)
    """Répertoire de persistance ChromaDB. Absolu ou ``~`` uniquement."""

    vector_store_collection: str = "default"
    """Nom de la collection Chroma."""

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    top_k: int = 5
    """Nombre de résultats retournés par défaut."""

    # ------------------------------------------------------------------
    # Rétention (opérations explicites, pas de LRU implicite)
    # ------------------------------------------------------------------

    max_events: int = 50_000
    """Seuil d'alerte (WARNING loggé si dépassé). Pas de suppression."""

    ttl_days: int | None = None
    """Durée de vie en jours. ``None`` → jamais d'expiration."""

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def __post_init__(self) -> None:
        """Valide et normalise les champs.

        - ``vector_store_path`` relatif → ``MemoryConfigError`` (fail-fast).
        - Autres champs invalides → WARNING + fallback défaut.
        """

        self._validate_embedding_model()
        self._validate_embedding_device()
        self._validate_vector_store_path()
        self._validate_vector_store_collection()
        self._validate_top_k()
        self._validate_max_events()
        self._validate_ttl_days()

    # ------------------------------------------------------------------

    def _validate_embedding_model(self) -> None:
        if (
            not isinstance(self.embedding_model, str)
            or not self.embedding_model.strip()
        ):
            warnings.warn(
                "MemoryConfig.embedding_model vide ou invalide. "
                f"Fallback: {_DEFAULT_EMBEDDING_MODEL!r}.",
                stacklevel=3,
            )
            object.__setattr__(
                self, "embedding_model", _DEFAULT_EMBEDDING_MODEL
            )

    def _validate_embedding_device(self) -> None:
        if (
            not isinstance(self.embedding_device, str)
            or not self.embedding_device.strip()
        ):
            warnings.warn(
                "MemoryConfig.embedding_device vide ou invalide. "
                "Fallback: 'cpu'.",
                stacklevel=3,
            )
            object.__setattr__(self, "embedding_device", "cpu")

    def _validate_vector_store_path(self) -> None:
        """Résout ``vector_store_path`` en absolu.

        Accepte : absolu, ``~`` (expanduser).
        Refuse : relatif (lève ``MemoryConfigError``, D-CONFIG-3).

        Pas de fallback silencieux sur un chemin relatif : on ne devine
        pas où l'utilisateur voulait stocker ses données précieuses.
        """
        raw = self.vector_store_path

        if not isinstance(raw, Path):
            try:
                raw = Path(str(raw))
            except (TypeError, ValueError) as exc:
                raise MemoryConfigError(
                    f"MemoryConfig.vector_store_path invalide "
                    f"({raw!r}): {exc}"
                ) from exc

        # expanduser : transforme ~ en home
        try:
            expanded = raw.expanduser()
        except (RuntimeError, KeyError) as exc:
            raise MemoryConfigError(
                f"MemoryConfig.vector_store_path: impossible d'étendre "
                f"'~' dans {raw!r} ({exc})."
            ) from exc

        if not expanded.is_absolute():
            raise MemoryConfigError(
                f"MemoryConfig.vector_store_path doit être un chemin "
                f"absolu ou commencer par '~'. Reçu : {raw!r}.\n"
                f"Pour stocker sous le projet, utilisez un chemin absolu "
                f"explicite (ex: '{Path.cwd() / raw}') en acceptant le "
                f"risque d'être supprimé par 'rm -rf' ou 'git clean -fdx'."
            )

        object.__setattr__(self, "vector_store_path", expanded.resolve())

    def _validate_vector_store_collection(self) -> None:
        if (
            not isinstance(self.vector_store_collection, str)
            or not self.vector_store_collection.strip()
        ):
            warnings.warn(
                "MemoryConfig.vector_store_collection vide ou invalide. "
                "Fallback: 'default'.",
                stacklevel=3,
            )
            object.__setattr__(self, "vector_store_collection", "default")

    def _validate_top_k(self) -> None:
        if not isinstance(self.top_k, int) or self.top_k < 1:
            warnings.warn(
                f"MemoryConfig.top_k doit être un int >= 1, reçu "
                f"{self.top_k!r}. Fallback: 5.",
                stacklevel=3,
            )
            object.__setattr__(self, "top_k", 5)

    def _validate_max_events(self) -> None:
        if not isinstance(self.max_events, int) or self.max_events < 1:
            warnings.warn(
                f"MemoryConfig.max_events doit être un int >= 1, reçu "
                f"{self.max_events!r}. Fallback: 50_000.",
                stacklevel=3,
            )
            object.__setattr__(self, "max_events", 50_000)

    def _validate_ttl_days(self) -> None:
        if self.ttl_days is None:
            return
        if not isinstance(self.ttl_days, int) or self.ttl_days < 1:
            warnings.warn(
                f"MemoryConfig.ttl_days doit être None ou int >= 1, "
                f"reçu {self.ttl_days!r}. Fallback: None.",
                stacklevel=3,
            )
            object.__setattr__(self, "ttl_days", None)


# ----------------------------------------------------------------------
# LOADER
# ----------------------------------------------------------------------


_CONFIG_RELATIVE_PATH: Path = Path("config") / "memory.json"


def _config_path() -> Path:
    """Chemin absolu du fichier de config (résolu depuis PROJECT_ROOT)."""
    # Import local pour éviter une dépendance circulaire potentielle
    # (constants.py n'importe pas memory/).
    from ..core.constants import PROJECT_ROOT

    return PROJECT_ROOT / _CONFIG_RELATIVE_PATH


def _coerce_field(raw: dict[str, Any], key: str) -> Any:
    """Retourne ``raw[key]`` si présent, sinon None (absent != null)."""
    return raw[key] if key in raw else None


def _build_from_dict(data: dict[str, Any]) -> MemoryConfig:
    """Construit une ``MemoryConfig`` depuis un dict brut (tolérant)."""
    kwargs: dict[str, Any] = {}

    for key in (
        "embedding_model",
        "embedding_device",
        "embedding_normalize",
        "embedding_local_files_only",
        "vector_store_collection",
        "top_k",
        "max_events",
        "ttl_days",
    ):
        value = _coerce_field(data, key)
        if value is not None:
            kwargs[key] = value

    path_value = _coerce_field(data, "vector_store_path")
    if path_value is not None:
        if not isinstance(path_value, str):
            raise MemoryConfigError(
                f"config/memory.json : 'vector_store_path' doit être "
                f"une chaîne, reçu {type(path_value).__name__}."
            )
        kwargs["vector_store_path"] = Path(path_value)

    return MemoryConfig(**kwargs)


@lru_cache(maxsize=1)
def load_memory_config() -> MemoryConfig:
    """Charge la config mémoire depuis ``config/memory.json``.

    Cached par process (comme ``load_ranking_config``). Si le fichier
    est absent, retourne ``MemoryConfig()`` (défauts).

    Comportement d'erreur (asymétrie volontaire) :

    - **Chemin relatif** dans le JSON → ``MemoryConfigError`` propagée.
      On ne peut pas démarrer avec une config qui place des données
      précieuses sous ``PROJECT_ROOT`` par accident.
    - **Autres champs invalides** → WARNING + fallback défaut.
    - **JSON corrompu / fichier absent** → défauts + WARNING.
    """
    path = _config_path()

    if not path.exists():
        _logger.debug("No memory config at %s — using defaults", path)
        return MemoryConfig()

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        _logger.warning(
            "Failed to load memory config %s: %s — using defaults",
            path,
            exc,
        )
        return MemoryConfig()

    if not isinstance(data, dict):
        _logger.warning(
            "Memory config %s is not a JSON object (got %s) — using defaults",
            path,
            type(data).__name__,
        )
        return MemoryConfig()

    try:
        return _build_from_dict(data)
    except MemoryConfigError:
        # Fail-fast : on ne masque pas un chemin relatif.
        raise
    except (TypeError, ValueError) as exc:
        _logger.warning(
            "Invalid memory config %s: %s — using defaults", path, exc
        )
        return MemoryConfig()
