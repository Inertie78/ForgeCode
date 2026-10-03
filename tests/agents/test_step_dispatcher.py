# tests/orchestrator/test_step_dispatcher.py

import pytest
from forgecode.agents.orchestrator.step_dispatcher.dispatcher import StepDispatcher


class DummyExecCtx:
    def __init__(self):
        self.backup = "backup-data"


@pytest.mark.asyncio
async def test_dispatch_analysis(monkeypatch):
    called = {"ok": False}

    async def fake_handler(orch, ctx, step, meta):
        called["ok"] = True

    # Patch le vrai handler utilisé par StepDispatcher
    monkeypatch.setattr(
        "forgecode.agents.orchestrator.step_dispatcher.handle_analysis",
        fake_handler
    )

    d = StepDispatcher()
    await d.dispatch(None, None, {"type": "analysis"}, {}, DummyExecCtx())
    assert called["ok"]


@pytest.mark.asyncio
async def test_dispatch_patch(monkeypatch):
    called = {"ok": False}

    async def fake_patch(orch, ctx, step, meta, backup):
        called["ok"] = backup == "backup-data"

    # Patch le vrai handler utilisé par StepDispatcher
    monkeypatch.setattr(
        "forgecode.agents.orchestrator.step_dispatcher.edit.handle_patch",
        fake_patch
    )

    d = StepDispatcher()
    await d.dispatch(
        None, None,
        {"type": "edit", "tool": "generate_patch_from_instructions"},
        {},
        DummyExecCtx()
    )
    assert called["ok"]


@pytest.mark.asyncio
async def test_unknown_step():
    meta = {"timeline": []}
    d = StepDispatcher()
    await d.dispatch(None, None, {"type": "???"}, meta, DummyExecCtx())
    assert "Unknown step type" in meta["timeline"][0]


class TestResultIsError:
    """Tests unitaires de _result_is_error (refactoring C → A)."""

    def test_none(self):
        assert StepDispatcher._result_is_error(None) is False

    def test_empty_string(self):
        assert StepDispatcher._result_is_error("") is False

    def test_string_error_prefix(self):
        assert StepDispatcher._result_is_error("error: something") is True

    def test_string_failed_prefix(self):
        assert StepDispatcher._result_is_error("failed: x") is True

    def test_string_exception_prefix(self):
        assert StepDispatcher._result_is_error("exception: x") is True

    def test_string_plain_error(self):
        assert StepDispatcher._result_is_error("error") is True

    def test_string_ok(self):
        assert StepDispatcher._result_is_error("all good") is False

    def test_dict_success_false(self):
        assert StepDispatcher._result_is_error({"success": False}) is True

    def test_dict_error_nonempty(self):
        assert StepDispatcher._result_is_error({"error": "boom"}) is True

    def test_dict_status_failed(self):
        assert StepDispatcher._result_is_error({"status": "failed"}) is True

    def test_dict_ok(self):
        assert StepDispatcher._result_is_error({"success": True}) is False

    def test_object_success_false(self):
        class R: success = False
        assert StepDispatcher._result_is_error(R()) is True

    def test_object_error(self):
        class R: error = "boom"
        assert StepDispatcher._result_is_error(R()) is True

    def test_object_ok(self):
        class R: success = True
        assert StepDispatcher._result_is_error(R()) is False

    def test_bool_false(self):
        assert StepDispatcher._result_is_error(False) is False
