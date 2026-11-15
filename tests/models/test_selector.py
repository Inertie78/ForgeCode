# tests/models/test_selector.py

from __future__ import annotations

import pytest

pytest.importorskip("torch")

from forgecode.models.selection.scoring.selector import ModelSelector


class DummyCfg:
    def __init__(self):
        self.extra = {"size_gb": 5}


class DummyMM:
    def __init__(self):
        self._registry = {
            "m1": {"role": "general", "backend": "llama_cpp", "tier": "core", "config": DummyCfg()},
            "m2": {"role": "reasoning", "backend": "ollama", "tier": "core", "config": DummyCfg()},
        }

    def list_models(self):
        return list(self._registry.keys())


def test_selector_pick_best():
    mm = DummyMM()
    sel = ModelSelector(mm)

    best = sel.pick_best_for_task("analysis")

    # Le sélecteur doit retourner un modèle existant
    assert best in mm.list_models()
