# core/context/ranking/config.py

"""Ranking configuration — loaded from config/ranking.json.

Provides a dataclass hierarchy (RankingConfig → BM25Config,
SBERTConfig, HybridConfig) and a cached loader. Defaults mirror
the JSON file, so missing keys or a missing file fall back to
sane values.

The `cache_folder` in SBERTConfig accepts `~` for the user home
directory. Use `resolved_cache_folder` to get the expanded path.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

from forgecode.core.constants import PROJECT_ROOT
from forgecode.core.logger import LoggerManager

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

RankingStrategy = Literal["lexical", "bm25", "sbert", "hybrid"]

DEFAULT_CONFIG_PATH: Path = PROJECT_ROOT / "config" / "ranking.json"

DEFAULT_SBERT_MODELS: tuple[str, ...] = (
    "all-MiniLM-L6-v2",
    "all-mpnet-base-v2",
)

# Valid sub-strategy names for hybrid fusion (excludes "hybrid" itself).
VALID_SUB_STRATEGIES: tuple[str, ...] = ("lexical", "bm25", "sbert")

# Default weight applied to Lexical when it participates in a hybrid
# fusion. Lexical has unconditional structural bonuses (see journal
# "Note ouverte pour le chantier 6"), so we down-weight it by default
# to avoid its false positives dominating the fusion.
DEFAULT_LEXICAL_WEIGHT: float = 0.5

DEFAULT_HYBRID_STRATEGIES: tuple[str, ...] = ("bm25", "sbert")

DEFAULT_HYBRID_WEIGHTS: dict[str, float] = {
    "lexical": DEFAULT_LEXICAL_WEIGHT,
    "bm25": 1.0,
    "sbert": 1.0,
}


# ---------------------------------------------------------------------------
# Sub-configs
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BM25Config:
    """BM25 parameters (Okapi)."""

    k1: float = 1.5
    b: float = 0.75

    def __post_init__(self) -> None:
        if self.k1 <= 0:
            raise ValueError(f"bm25.k1 must be positive, got {self.k1}")
        if not 0.0 <= self.b <= 1.0:
            raise ValueError(f"bm25.b must be in [0, 1], got {self.b}")


@dataclass(frozen=True, slots=True)
class SBERTConfig:
    """SBERT parameters.

    Attributes:
        model: Model name (must be in `available_models`).
        cache_folder: Cache directory. `~` is expanded at use time
            via `resolved_cache_folder`. May be empty to fall back
            to the default Hugging Face cache (HF_HOME).
        available_models: Whitelist of allowed model names. Acts
            both as documentation and as a guard rail.
        local_files_only: If True, never contact HuggingFace to
            check for model updates. The model must already be
            in `cache_folder`. Set False only for the first
            download. (D-SBERT-OFFLINE)
    """

    model: str = "all-mpnet-base-v2"
    cache_folder: str = "~/models/sbert"
    available_models: tuple[str, ...] = DEFAULT_SBERT_MODELS

    local_files_only: bool = True

    def __post_init__(self) -> None:
        if self.model not in self.available_models:
            raise ValueError(
                f"sbert.model {self.model!r} is not in available_models "
                f"{self.available_models!r}"
            )

    @property
    def resolved_cache_folder(self) -> str | None:
        """Return the cache folder with `~` expanded, or None.

        Returns None if `cache_folder` is empty, meaning the caller
        should fall back to the default Hugging Face cache (HF_HOME).
        """
        if not self.cache_folder:
            return None
        return os.path.expanduser(self.cache_folder)


@dataclass(slots=True)
class HybridConfig:
    """Hybrid ranking parameters (RRF fusion).

    Attributes:
        fusion: Fusion method. Only "rrf" is supported for now.
        strategies: Strategies to fuse, in iteration order. RRF is
            commutative, so order does not affect the final score;
            it only defines the internal iteration order. Default
            is (bm25, sbert): two complementary signals (precision
            via BM25, semantics via SBERT).
        weights: Per-strategy weight in the fusion. Values are
            normalized at use time (weight / sum). Lexical gets
            0.5 by default to mitigate its unconditional bonuses.
        rrf_k: RRF smoothing constant (Cormack et al., SIGIR 2009).
            Fixed at 60 by convention; not exposed for tuning.

    Note:
        This dataclass is NOT frozen: `weights` is a mutable dict,
        and forcing immutability through tuples would hurt
        readability for no real gain. The class is treated as
        read-only by convention.
    """

    fusion: Literal["rrf"] = "rrf"
    strategies: tuple[str, ...] = DEFAULT_HYBRID_STRATEGIES
    weights: dict[str, float] = field(
        default_factory=lambda: dict(DEFAULT_HYBRID_WEIGHTS)
    )
    rrf_k: int = 60

    def __post_init__(self) -> None:
        if not self.strategies:
            raise ValueError("hybrid.strategies must not be empty")
        if self.rrf_k <= 0:
            raise ValueError(
                f"hybrid.rrf_k must be positive, got {self.rrf_k}"
            )
        for name in self.strategies:
            if name not in VALID_SUB_STRATEGIES:
                raise ValueError(
                    f"hybrid.strategies contains unknown strategy: {name!r}"
                )
        for name, weight in self.weights.items():
            if name not in VALID_SUB_STRATEGIES:
                raise ValueError(
                    f"hybrid.weights contains unknown strategy: {name!r}"
                )
            if weight <= 0:
                raise ValueError(
                    f"hybrid.weights[{name!r}] must be positive, got {weight}"
                )

    def weight_for(self, strategy: str) -> float:
        """Return the configured weight for `strategy`, or 1.0."""
        return self.weights.get(strategy, 1.0)


# ---------------------------------------------------------------------------
# Top-level config
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RankingConfig:
    """Top-level ranking configuration.

    Loaded from `config/ranking.json` via `load_ranking_config()`.
    All fields have defaults so the code works without a config
    file (e.g. in tests or fresh installs).
    """

    strategy: RankingStrategy = "lexical"
    bm25: BM25Config = field(default_factory=BM25Config)
    sbert: SBERTConfig = field(default_factory=SBERTConfig)
    hybrid: HybridConfig = field(default_factory=HybridConfig)


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------


def load_ranking_config(
    path: Path | str | None = None,
) -> RankingConfig:
    """Load ranking config from a JSON file.

    If `path` is None, uses `DEFAULT_CONFIG_PATH`. If the file does
    not exist or is malformed, returns `RankingConfig()` with
    defaults (a warning is logged for malformed files).

    The result is cached: the file is read once per process. To
    force a reload (e.g. in tests), call
    `load_ranking_config.cache_clear()`.
    """
    resolved = _resolve_path(path)
    return _load_ranking_config_cached(str(resolved))


def _resolve_path(path: Path | str | None) -> Path:
    if path is None:
        return DEFAULT_CONFIG_PATH
    return Path(path)


@lru_cache(maxsize=1)
def _load_ranking_config_cached(path_str: str) -> RankingConfig:
    logger = LoggerManager.get_logger(__name__)
    path = Path(path_str)

    if not path.exists():
        logger.debug("Ranking config not found at %s, using defaults", path)
        return RankingConfig()

    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning(
            "Failed to load ranking config from %s: %s — using defaults",
            path,
            exc,
        )
        return RankingConfig()

    if not isinstance(data, dict):
        logger.warning(
            "Ranking config at %s is not a JSON object — using defaults",
            path,
        )
        return RankingConfig()

    try:
        return _build_from_dict(data)
    except (TypeError, ValueError) as exc:
        logger.warning(
            "Invalid ranking config at %s: %s — using defaults",
            path,
            exc,
        )
        return RankingConfig()


def _build_from_dict(data: dict) -> RankingConfig:
    """Build a RankingConfig from a raw dict.

    Unknown keys in sub-configs are ignored (forward compatibility).
    Raises TypeError/ValueError for genuinely invalid values.
    """
    bm25 = BM25Config(**_filter_keys(data.get("bm25", {}), BM25Config))

    sbert_raw = data.get("sbert", {})
    if "available_models" in sbert_raw:
        sbert_raw = {
            **sbert_raw,
            "available_models": tuple(sbert_raw["available_models"]),
        }
    sbert = SBERTConfig(**_filter_keys(sbert_raw, SBERTConfig))

    hybrid_raw = data.get("hybrid", {})
    if "strategies" in hybrid_raw:
        hybrid_raw = {
            **hybrid_raw,
            "strategies": tuple(hybrid_raw["strategies"]),
        }
    hybrid = HybridConfig(**_filter_keys(hybrid_raw, HybridConfig))

    return RankingConfig(
        strategy=data.get("strategy", "lexical"),
        bm25=bm25,
        sbert=sbert,
        hybrid=hybrid,
    )


def _filter_keys(data: dict, cls: type) -> dict:
    """Drop keys not declared as fields on `cls`."""
    if not isinstance(data, dict):
        return {}
    valid = set(cls.__dataclass_fields__)
    return {k: v for k, v in data.items() if k in valid}
