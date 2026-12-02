# tests/memory/test_procedural_factory.py

"""Tests D34.2-03 : factory ``build_default_procedural_memory``.

On teste le **câblage** de la factory (VectorStore + SentenceEmbedder +
ProceduralMemory), pas le chargement réel des deps optionnelles
(``[semantic]``, ``[vector]``). La CI minimale n'installe pas ces deps ;
les tests legacy du bloc 33 utilisent déjà des factories fake pour la
même raison (D36).
"""

from __future__ import annotations

import sys
from unittest.mock import MagicMock, patch

import pytest

from forgecode.memory import procedural as proc_mod


def test_factory_wires_default_deps() -> None:
    """D34.2-03 : la factory câble VectorStore + SentenceEmbedder.

    D34.2-03 : la composition root (``components.py``) est le seul
    appelant en prod. La factory ne fait que câbler les deps par
    défaut ; on teste ce câblage sans charger SBERT/Chroma.
    """
    fake_store = MagicMock(name="store")
    fake_store.is_available.return_value = True
    fake_embedder = MagicMock(name="embedder")

    # Patch sur ``forgecode.memory.procedural`` (noms importés au
    # module), pas sur les modules sources : c'est le piège classique
    # du mocking Python (D28-quater).
    with patch(
        "forgecode.memory.procedural.VectorStore",
        return_value=fake_store,
    ), patch(
        "forgecode.memory.procedural.SentenceEmbedder",
        return_value=fake_embedder,
    ):
        memory = proc_mod.build_default_procedural_memory()

    assert isinstance(memory, proc_mod.ProceduralMemory)
    assert memory._store is fake_store
    assert memory._embedder is fake_embedder


def test_factory_uses_procedural_plans_collection() -> None:
    """D34.2-03 : la factory cible la collection ``procedural_plans`` (D2)."""
    from forgecode.memory.config import MemoryConfig

    captured: dict[str, object] = {}

    fake_store = MagicMock(name="store")
    fake_store.is_available.return_value = True

    def fake_vector_store_init(*, config, **_kw):
        captured["config"] = config
        return fake_store

    with patch(
        "forgecode.memory.procedural.VectorStore",
        side_effect=fake_vector_store_init,
    ), patch(
        "forgecode.memory.procedural.SentenceEmbedder",
        return_value=MagicMock(),
    ):
        proc_mod.build_default_procedural_memory()

    config = captured["config"]
    assert isinstance(config, MemoryConfig)
    assert config.vector_store_collection == proc_mod._COLLECTION_NAME


def test_factory_raises_when_deps_missing() -> None:
    """D34.2-03 : deps manquantes → ImportError (l'appelant catch).

    La factory ne catch **pas** : c'est la composition root
    (``components._build_procedural_memory``) qui catch et log.
    """
    with patch.dict(sys.modules, {"forgecode.memory.config": None}):
        with pytest.raises(ImportError):
            proc_mod.build_default_procedural_memory()
