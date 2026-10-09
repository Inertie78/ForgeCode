# tests/agents/specialized/reviewer/test_auto_approve_write_file.py

"""
Tests pour la dette #21 : auto-approve conditionnel de write_file.

- Création (existed_before=False) → auto-approve
- Écrasement (existed_before=True) → pas d'auto-approve (review LLM)
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from forgecode.agents.specialized.reviewer.auto_approve import (
    should_auto_approve,
)
from forgecode.agents.specialized.reviewer.signals import (
    detect_auto_approve_signal,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


class _Ctx:
    """Contexte minimal pour tester should_auto_approve."""

    def __init__(self, last_result: Any = "", last_step: Any = None):
        self.last_result = last_result
        self.last_step = last_step
        self.metadata: dict[str, Any] = {}


def _write_result(existed_before: bool, path: str = "src/x.py") -> str:
    """Construit un last_result simulant la sortie du handler."""
    return json.dumps(
        {
            "success": True,
            "message": f"File written: {path}",
            "path": path,
            "existed_before": existed_before,
        }
    )


# ---------------------------------------------------------------------------
# SIGNAL
# ---------------------------------------------------------------------------


class TestSignalFileCreation:
    def test_new_file_auto_approves(self):
        """Création → signal retourné."""
        signal = detect_auto_approve_signal(_write_result(existed_before=False))
        assert signal is not None
        assert "write_file" in signal
        assert "new file" in signal

    def test_overwrite_does_not_auto_approve(self):
        """Écrasement → signal None."""
        signal = detect_auto_approve_signal(_write_result(existed_before=True))
        assert signal is None

    def test_missing_existed_before_defaults_to_false(self):
        """Données historiques (pas de flag) → auto-approve (compat)."""
        payload = json.dumps(
            {"success": True, "message": "File written: x.py", "path": "x.py"}
        )
        signal = detect_auto_approve_signal(payload)
        assert signal is not None
        assert "write_file" in signal

    def test_directory_creation_still_auto_approves(self):
        """Directory creation → inchangé."""
        payload = json.dumps(
            {"success": True, "message": "Directory created: src/"}
        )
        signal = detect_auto_approve_signal(payload)
        assert signal is not None
        assert "directory" in signal


# ---------------------------------------------------------------------------
# SHOULD_AUTO_APPROVE
# ---------------------------------------------------------------------------


class TestShouldAutoApprove:
    def test_new_file_via_signal(self):
        ctx = _Ctx(last_result=_write_result(existed_before=False))
        assert should_auto_approve(ctx) is True

    def test_overwrite_via_signal(self):
        """Écrasement → pas d'auto-approve via le signal."""
        ctx = _Ctx(last_result=_write_result(existed_before=True))
        # Aucun step_type / tool_name dans ce ctx, donc seulement
        # le signal compte. Doit retourner False.
        assert should_auto_approve(ctx) is False

    def test_overwrite_via_tool_name_does_not_auto_approve(self):
        """
        Même si last_step.tool == "write_file", le retrait de
        AUTO_APPROVE_TOOLS doit empêcher l'auto-approve.
        """
        ctx = _Ctx(
            last_result=_write_result(existed_before=True),
            last_step={"tool": "write_file", "path": "x.py"},
        )
        assert should_auto_approve(ctx) is False
