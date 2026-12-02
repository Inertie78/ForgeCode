# tests/memory/test_procedural_factory.py

"""Tests D34.2-03 : factory ``build_default_procedural_memory``."""

from __future__ import annotations

import sys
from unittest.mock import patch

import pytest

from forgecode.memory import procedural as proc_mod


def test_factory_returns_procedural_memory() -> None:
    """D34.2-03 : la factory retourne une instance utilisable."""
    memory = proc_mod.build_default_procedural_memory()
    assert isinstance(memory, proc_mod.ProceduralMemory)


def test_factory_raises_when_deps_missing() -> None:
    """D34.2-03 : deps manquantes → ImportError (l'appelant catch).

    La factory ne catch **pas** : c'est la composition root
    (``components._build_procedural_memory``) qui catch et log.
    """
    with patch.dict(sys.modules, {"forgecode.memory.config": None}):
        with pytest.raises(ImportError):
            proc_mod.build_default_procedural_memory()
