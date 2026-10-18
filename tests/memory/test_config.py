# tests/memory/test_config.py

"""Tests de MemoryConfig et load_memory_config (chantier 0 du bloc 7).

Couvre les décisions D-CONFIG-1 (pas de flag d'activation),
D-CONFIG-2 (chemin XDG par défaut) et D-CONFIG-3 (chemins relatifs
refusés).
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import platformdirs
import pytest

from forgecode.memory.config import (
    MemoryConfig,
    MemoryConfigError,
    load_memory_config,
)


# ----------------------------------------------------------------------
# DÉFAUTS
# ----------------------------------------------------------------------


def test_defaults_are_safe() -> None:
    """Les défauts sont sûrs : pas de flag, pas de TTL, XDG."""
    config = MemoryConfig()

    assert config.embedding_model == "all-MiniLM-L6-v2"
    assert config.embedding_device == "cpu"
    assert config.embedding_normalize is True
    assert config.embedding_local_files_only is True
    assert config.vector_store_collection == "default"
    assert config.top_k == 5
    assert config.max_events == 50_000
    assert config.ttl_days is None


def test_no_activation_flag_exists() -> None:
    """D-CONFIG-1 : aucun flag d'activation dans MemoryConfig."""
    config = MemoryConfig()
    assert not hasattr(config, "enabled")
    assert not hasattr(config, "disabled_by_user")


def test_default_store_path_is_xdg_data_dir() -> None:
    """D-CONFIG-2 : défaut = platformdirs.user_data_dir('forgecode')."""
    config = MemoryConfig()
    expected = Path(platformdirs.user_data_dir("forgecode")) / "memory"
    assert config.vector_store_path == expected.resolve()
    assert config.vector_store_path.is_absolute()


def test_default_store_path_survives_repo_cleanup() -> None:
    """Le défaut n'est PAS sous PROJECT_ROOT (survit à `git clean -fdx`)."""
    from forgecode.core.constants import PROJECT_ROOT

    config = MemoryConfig()
    assert not config.vector_store_path.is_relative_to(PROJECT_ROOT)


# ----------------------------------------------------------------------
# VALIDATION — vector_store_path (D-CONFIG-3)
# ----------------------------------------------------------------------


def test_relative_store_path_raises() -> None:
    """D-CONFIG-3 : un chemin relatif lève MemoryConfigError."""
    with pytest.raises(MemoryConfigError, match="absolu"):
        MemoryConfig(vector_store_path=Path("data/mem"))


def test_relative_string_path_raises() -> None:
    """Idem si l'utilisateur passe une string (coercion puis refus)."""
    with pytest.raises(MemoryConfigError, match="absolu"):
        MemoryConfig(vector_store_path="data/mem")  # type: ignore[arg-type]


def test_absolute_store_path_preserved() -> None:
    """Un chemin absolu est conservé (et résolu)."""
    config = MemoryConfig(vector_store_path=Path("/tmp/forge-mem"))
    assert config.vector_store_path == Path("/tmp/forge-mem").resolve()


def test_tilde_store_path_expanded() -> None:
    """Un chemin avec ~ est expansé puis résolu."""
    config = MemoryConfig(vector_store_path=Path("~/forge-mem-test"))
    assert config.vector_store_path == Path.home() / "forge-mem-test"
    assert config.vector_store_path.is_absolute()


def test_store_path_invalid_type_raises() -> None:
    """Type non convertible en Path → MemoryConfigError (pas de crash)."""
    with pytest.raises(MemoryConfigError):
        MemoryConfig(vector_store_path=object())  # type: ignore[arg-type]


# ----------------------------------------------------------------------
# VALIDATION — autres champs (WARNING + fallback, pas de crash)
# ----------------------------------------------------------------------


def test_top_k_invalid_falls_back_to_5() -> None:
    with pytest.warns(UserWarning, match="top_k"):
        config = MemoryConfig(top_k=0)
    assert config.top_k == 5


def test_ttl_days_negative_falls_back_to_none() -> None:
    with pytest.warns(UserWarning, match="ttl_days"):
        config = MemoryConfig(ttl_days=-1)
    assert config.ttl_days is None


def test_ttl_days_positive_kept() -> None:
    config = MemoryConfig(ttl_days=90)
    assert config.ttl_days == 90


def test_empty_collection_falls_back_to_default() -> None:
    with pytest.warns(UserWarning, match="collection"):
        config = MemoryConfig(vector_store_collection="   ")
    assert config.vector_store_collection == "default"


# ----------------------------------------------------------------------
# IMMUTABILITÉ
# ----------------------------------------------------------------------


def test_config_is_frozen() -> None:
    config = MemoryConfig()
    with pytest.raises(Exception):  # FrozenInstanceError
        config.top_k = 10  # type: ignore[misc]


# ----------------------------------------------------------------------
# LOADER
# ----------------------------------------------------------------------


def _write_config(tmp_path: Path, payload: dict) -> Path:
    """Helper : écrit un memory.json dans tmp_path et retourne son chemin."""
    path = tmp_path / "memory.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_loader_returns_defaults_when_file_absent(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fichier absent → MemoryConfig() avec défauts."""
    import forgecode.memory.config as cfg_module

    monkeypatch.setattr(cfg_module, "_config_path", lambda: tmp_path / "nope.json")
    load_memory_config.cache_clear()

    config = load_memory_config()
    assert config.embedding_model == "all-MiniLM-L6-v2"
    assert config.ttl_days is None


def test_loader_parses_valid_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """JSON valide → champs appliqués."""
    import forgecode.memory.config as cfg_module

    path = _write_config(
        tmp_path,
        {
            "embedding_model": "all-mpnet-base-v2",
            "top_k": 10,
            "ttl_days": 30,
            "vector_store_path": "/tmp/forge-mem",
        },
    )
    monkeypatch.setattr(cfg_module, "_config_path", lambda: path)
    load_memory_config.cache_clear()

    config = load_memory_config()
    assert config.embedding_model == "all-mpnet-base-v2"
    assert config.top_k == 10
    assert config.ttl_days == 30
    assert config.vector_store_path == Path("/tmp/forge-mem").resolve()


def test_loader_relative_path_in_json_raises(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-CONFIG-3 : chemin relatif dans le JSON → MemoryConfigError propagée."""
    import forgecode.memory.config as cfg_module

    path = _write_config(tmp_path, {"vector_store_path": "data/mem"})
    monkeypatch.setattr(cfg_module, "_config_path", lambda: path)
    load_memory_config.cache_clear()

    with pytest.raises(MemoryConfigError, match="absolu"):
        load_memory_config()


def test_loader_invalid_json_falls_back_to_defaults(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """JSON corrompu → WARNING + défauts."""
    import forgecode.memory.config as cfg_module

    path = tmp_path / "memory.json"
    path.write_text("{ not valid json", encoding="utf-8")
    monkeypatch.setattr(cfg_module, "_config_path", lambda: path)
    load_memory_config.cache_clear()

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        config = load_memory_config()

    assert config.embedding_model == "all-MiniLM-L6-v2"


def test_loader_is_cached() -> None:
    """load_memory_config est cached (2 appels = même instance)."""
    load_memory_config.cache_clear()
    a = load_memory_config()
    b = load_memory_config()
    assert a is b
