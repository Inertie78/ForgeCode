# tests/chat/tui/conftest.py

"""Fixtures partagées pour les tests TUI.

Le skip conditionnel de ``prompt_toolkit`` doit être exécuté AVANT
l'import de ``tests.chat.tui._fakes`` : ce dernier importe
transitivement ``forgecode.chat.tui`` (→ ``app.py`` → ``prompt_toolkit``).
Sans ce skip, la collecte échoue avec ``ModuleNotFoundError`` dans les
environnements qui n'ont pas l'extra ``[tui]``.

L'import de ``_fakes`` est donc délibérément placé après le
``pytest.importorskip`` — d'où le ``disable=wrong-import-position``.
"""
# pylint: disable=wrong-import-position
from __future__ import annotations

import pytest

# Skip AVANT tout import qui pourrait déclencher prompt_toolkit.
pytest.importorskip("prompt_toolkit")

from tests.chat.tui._fakes import FakeBus, FakeTUI


@pytest.fixture
def fake_tui() -> FakeTUI:
    """Instance neuve de :class:`FakeTUI` pour un test."""
    return FakeTUI()


@pytest.fixture
def fake_bus() -> FakeBus:
    """Instance neuve de :class:`FakeBus` pour un test."""
    return FakeBus()
