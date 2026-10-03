# tests/agents/orchestrator/executor/step/test_executor_log_patch.py

"""Tests pour _log_patch_after : pas de faux positifs "patch LOST".

Contrat : seul le step "review" doit produire metadata["patch"].
Les autres steps (list, read, write_file, finish, edit, ast_edit,
analysis, test) n'ont pas cette obligation et ne doivent PAS
déclencher de warning.
"""
from __future__ import annotations

import logging
from typing import Any

import pytest

from forgecode.agents.orchestrator.executor.step.executor import (
    _log_context_before,
    _log_patch_after,
)


class _FakeCtx:
    """Contexte minimal pour tester _log_patch_after."""

    def __init__(self, metadata: dict[str, Any] | None = None) -> None:
        self.metadata = metadata if metadata is not None else {}


# ---------------------------------------------------------------------------
# CAS 1 : steps NON producteurs de patch → pas de warning
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "step_type",
    [
        "list",
        "read",
        "write_file",
        "finish",
        "analysis",
        "test",
        "edit",       # alimente metadata["patch"] en amont, mais
                      # l'absence est gérée par handle_edit_outcome
        "ast_edit",   # ne touche jamais ctx.metadata
    ],
)
def test_no_warning_for_non_patch_steps(
    step_type: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Un step non-producteur ne doit PAS logger 'patch LOST'."""
    ctx = _FakeCtx(metadata={})

    with caplog.at_level(logging.WARNING):
        _log_patch_after(step_type, ctx)

    assert "patch LOST" not in caplog.text, (
        f"Faux positif détecté pour step_type={step_type!r}"
    )


# ---------------------------------------------------------------------------
# CAS 2 : step "review" sans patch → warning légitime
# ---------------------------------------------------------------------------

def test_warning_when_review_has_no_patch(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Le step 'review' DOIT logger un warning si le patch est absent."""
    ctx = _FakeCtx(metadata={})

    with caplog.at_level(logging.WARNING):
        _log_patch_after("review", ctx)

    assert "patch LOST" in caplog.text


# ---------------------------------------------------------------------------
# CAS 3 : step "review" avec patch → pas de warning
# ---------------------------------------------------------------------------

def test_no_warning_when_review_has_patch(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Le step 'review' ne warn pas si le patch est présent."""
    ctx = _FakeCtx(
        metadata={
            "patch": {
                "path": "solution.py",
                "new_content": "def f(): pass\n",
                "type": "pre_review_patch",
            }
        }
    )

    with caplog.at_level(logging.WARNING):
        _log_patch_after("review", ctx)

    assert "patch LOST" not in caplog.text


@pytest.mark.parametrize(
    "step_type",
    [
        "list", "read", "write_file", "finish",
        "analysis", "test", "edit", "ast_edit",
    ],
)
def test_log_context_before_no_false_positive(
    step_type: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """_log_context_before ne doit pas warn 'NO patch' pour les non-producteurs."""
    ctx = _FakeCtx(metadata={})

    with caplog.at_level(logging.WARNING):
        _log_context_before(step_type, ctx)

    assert "NO 'patch' key" not in caplog.text


def test_log_context_before_warns_for_review(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """_log_context_before DOIT warn si review sans patch."""
    ctx = _FakeCtx(metadata={})

    with caplog.at_level(logging.WARNING):
        _log_context_before("review", ctx)

    assert "NO 'patch' key" in caplog.text
