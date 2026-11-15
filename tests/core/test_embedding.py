# tests/core/test_embedding.py

"""Tests de SentenceEmbedder (chantier 1 du bloc 7).

Tous les tests utilisent ``model_factory`` injectable : jamais de GPU,
jamais de disque, jamais de réseau (L1).
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import numpy as np
import pytest

pytest.importorskip("sentence_transformers")

from forgecode.core.embedding import (
    DEFAULT_EMBEDDING_MODEL,
    SentenceEmbedder,
    is_sentence_transformers_installed,
)


# ----------------------------------------------------------------------
# FAKE MODEL
# ----------------------------------------------------------------------


class FakeModel:
    """Faux SentenceTransformer : ``encode`` déterministe, sans I/O."""

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim
        self.encode_calls: list[dict[str, Any]] = []

    def encode(
        self,
        texts: list[str],
        *,
        convert_to_numpy: bool = True,
        normalize_embeddings: bool = True,
    ) -> np.ndarray:
        self.encode_calls.append({
            "texts": list(texts),
            "convert_to_numpy": convert_to_numpy,
            "normalize_embeddings": normalize_embeddings,
        })
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, text in enumerate(texts):
            out[i, 0] = float(len(text))
            if self.dim > 1:
                out[i, 1] = float(len(text) % 7)
        if normalize_embeddings:
            norms = np.linalg.norm(out, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            out = out / norms
        return out


@pytest.fixture()
def fake_factory() -> tuple[list[str], Any, FakeModel]:
    """Retourne ``(calls, factory, model)`` pour inspection."""
    calls: list[str] = []
    model = FakeModel()

    def factory(model_name: str) -> FakeModel:
        calls.append(model_name)
        return model

    return calls, factory, model


# ----------------------------------------------------------------------
# CONSTRUCTION
# ----------------------------------------------------------------------


def test_default_model_name() -> None:
    embedder = SentenceEmbedder()
    assert embedder.model_name == DEFAULT_EMBEDDING_MODEL
    assert DEFAULT_EMBEDDING_MODEL == "all-MiniLM-L6-v2"


def test_dim_known_model() -> None:
    embedder = SentenceEmbedder("all-MiniLM-L6-v2")
    assert embedder.dim == 384


def test_dim_mpnet() -> None:
    embedder = SentenceEmbedder("all-mpnet-base-v2")
    assert embedder.dim == 768


def test_unknown_model_raises() -> None:
    with pytest.raises(ValueError, match="inconnu"):
        SentenceEmbedder("model-inexistant")


def test_empty_model_name_raises() -> None:
    with pytest.raises(ValueError):
        SentenceEmbedder("")


def test_cache_folder_tilde_expanded() -> None:
    embedder = SentenceEmbedder(cache_folder="~/forge-emb-test")
    assert embedder.cache_folder is not None
    assert embedder.cache_folder.is_absolute()
    assert embedder.cache_folder.name == "forge-emb-test"


def test_cache_folder_none_stays_none() -> None:
    embedder = SentenceEmbedder(cache_folder=None)
    assert embedder.cache_folder is None


# ----------------------------------------------------------------------
# LAZY LOADING
# ----------------------------------------------------------------------


def test_no_model_load_at_init(fake_factory: tuple[list[str], Any, FakeModel]) -> None:
    calls, factory, _ = fake_factory
    SentenceEmbedder(model_factory=factory)
    assert calls == []  # rien n'a été chargé


def test_embed_triggers_load(fake_factory: tuple[list[str], Any, FakeModel]) -> None:
    calls, factory, _ = fake_factory
    embedder = SentenceEmbedder(model_factory=factory)
    embedder.embed(["hello"])
    assert calls == ["all-MiniLM-L6-v2"]


def test_embed_caches_model(fake_factory: tuple[list[str], Any, FakeModel]) -> None:
    calls, factory, _ = fake_factory
    embedder = SentenceEmbedder(model_factory=factory)
    embedder.embed(["a"])
    embedder.embed(["b"])
    embedder.embed(["c"])
    assert calls == ["all-MiniLM-L6-v2"]  # une seule fois


def test_embed_empty_list_no_load(fake_factory: tuple[list[str], Any, FakeModel]) -> None:
    calls, factory, _ = fake_factory
    embedder = SentenceEmbedder(model_factory=factory)
    result = embedder.embed([])
    assert result.shape == (0, 384)
    assert result.dtype == np.float32
    assert calls == []  # pas de chargement


# ----------------------------------------------------------------------
# EMBED — CONTRAT
# ----------------------------------------------------------------------


def test_embed_shape_and_dtype(fake_factory: tuple[list[str], Any, FakeModel]) -> None:
    _, factory, _ = fake_factory
    embedder = SentenceEmbedder(model_factory=factory)
    result = embedder.embed(["hello", "world", "!"])
    assert result.shape == (3, 384)
    assert result.dtype == np.float32


def test_embed_normalized(fake_factory: tuple[list[str], Any, FakeModel]) -> None:
    _, factory, _ = fake_factory
    embedder = SentenceEmbedder(model_factory=factory, normalize=True)
    result = embedder.embed(["hello", "world"])
    norms = np.linalg.norm(result, axis=1)
    np.testing.assert_allclose(norms, [1.0, 1.0], atol=1e-5)


def test_embed_not_normalized_when_disabled(
    fake_factory: tuple[list[str], Any, FakeModel],
) -> None:
    _, factory, _ = fake_factory
    embedder = SentenceEmbedder(model_factory=factory, normalize=False)
    result = embedder.embed(["hello"])
    # FakeModel renvoie len(text)=5 en dim 0, 5%7=5 en dim 1 → norme > 1
    assert np.linalg.norm(result[0]) > 1.0


def test_embed_passes_flags_to_model(
    fake_factory: tuple[list[str], Any, FakeModel],
) -> None:
    _, factory, model = fake_factory
    embedder = SentenceEmbedder(model_factory=factory, normalize=True)
    embedder.embed(["x"])
    assert model.encode_calls[-1]["convert_to_numpy"] is True
    assert model.encode_calls[-1]["normalize_embeddings"] is True


def test_embed_rejects_non_list(fake_factory: tuple[list[str], Any, FakeModel]) -> None:
    _, factory, _ = fake_factory
    embedder = SentenceEmbedder(model_factory=factory)
    with pytest.raises(TypeError, match="list"):
        embedder.embed("not a list")  # type: ignore[arg-type]


# ----------------------------------------------------------------------
# DISPONIBILITÉ
# ----------------------------------------------------------------------


def test_is_available_matches_find_spec() -> None:
    embedder = SentenceEmbedder()
    expected = is_sentence_transformers_installed()
    assert embedder.is_available() is expected


def test_embed_raises_when_unavailable(
    fake_factory: tuple[list[str], Any, FakeModel],
) -> None:
    """Simule l'absence de sentence-transformers."""
    _, factory, _ = fake_factory
    with patch(
        "forgecode.core.embedding.is_sentence_transformers_installed",
        return_value=False,
    ):
        embedder = SentenceEmbedder(model_factory=factory)
        with pytest.raises(RuntimeError, match="not installed"):
            embedder.embed(["hello"])


def test_default_factory_raises_clean_error_if_missing() -> None:
    """Sans ST installé et sans factory : RuntimeError avant factory."""
    with patch(
        "forgecode.core.embedding.is_sentence_transformers_installed",
        return_value=False,
    ):
        embedder = SentenceEmbedder()  # factory par défaut
        with pytest.raises(RuntimeError, match="sentence-transformers"):
            embedder.embed(["x"])
