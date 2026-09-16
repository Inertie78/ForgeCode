# tests/agents/orchestrator/test_heavy_detector.py

from __future__ import annotations

from agents.orchestrator.heavy_detector import is_heavy_model


class FakeModelManager:
    def __init__(self, entry: dict | None) -> None:
        self._entry = entry

    def get_current_entry(self) -> dict | None:
        return self._entry


# ---------------------------------------------------------------------------
# Cas None
# ---------------------------------------------------------------------------


def test_heavy_none_model_manager():
    assert is_heavy_model(None) is False


def test_heavy_no_current_entry():
    mm = FakeModelManager(None)
    assert is_heavy_model(mm) is False


# ---------------------------------------------------------------------------
# Cas valides
# ---------------------------------------------------------------------------


def test_heavy_flag_true():
    mm = FakeModelManager({"extra": {"heavy": True}})
    assert is_heavy_model(mm) is True


def test_heavy_flag_false():
    mm = FakeModelManager({"extra": {"heavy": False}})
    assert is_heavy_model(mm) is False


def test_heavy_flag_missing():
    mm = FakeModelManager({"extra": {}})
    assert is_heavy_model(mm) is False


def test_heavy_extra_missing():
    mm = FakeModelManager({})
    assert is_heavy_model(mm) is False