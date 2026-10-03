# tests/agents/orchestrator/executor/retry/test_retry_loop_ast_edit.py

"""Tests que retry_loop traite ast_edit comme un edit."""

from __future__ import annotations

import pytest

from forgecode.agents.orchestrator.executor.constants import EDIT_STEP_TYPES
from forgecode.agents.orchestrator.executor.retry.constants import STEP_TYPE_EDIT


class TestEditStepTypes:
    def test_ast_edit_is_an_edit_step_type(self):
        """ast_edit doit être traité comme un edit."""
        assert "ast_edit" in EDIT_STEP_TYPES

    def test_edit_is_an_edit_step_type(self):
        """edit doit être traité comme un edit."""
        assert "edit" in EDIT_STEP_TYPES

    def test_step_type_edit_is_in_set(self):
        """La constante STEP_TYPE_EDIT doit être dans EDIT_STEP_TYPES."""
        assert STEP_TYPE_EDIT in EDIT_STEP_TYPES
