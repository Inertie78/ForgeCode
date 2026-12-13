# tests/chat/tui/test_app_context.py

"""Tests du contexte dans ChatTUI (P2.4)."""

from __future__ import annotations

from unittest.mock import MagicMock

from forgecode.chat.tui.app import ChatTUI
from forgecode.chat.tui.context import ContextSnapshot


def test_chat_tui_set_context() -> None:
    """``set_context`` met à jour ``_context`` et invalide."""
    tui = ChatTUI.__new__(ChatTUI)  # pas d'__init__ (évite prompt_toolkit)
    tui._context = None
    tui.app = MagicMock()

    ctx = ContextSnapshot(tests_failed=3)
    tui.set_context(ctx)

    assert tui._context is ctx
    tui.app.invalidate.assert_called_once()
