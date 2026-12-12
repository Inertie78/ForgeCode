# tests/chat/tui/conftest.py
from __future__ import annotations
import pytest
from tests.chat.tui._fakes import FakeBus, FakeTUI

@pytest.fixture
def fake_tui() -> FakeTUI:
    return FakeTUI()

@pytest.fixture
def fake_bus() -> FakeBus:
    return FakeBus()
