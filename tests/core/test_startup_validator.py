# tests/core/test_startup_validator.py

from forgecode.agents.orchestrator.startup_validator import StartupValidator


def test_startup_validator(monkeypatch):
    called = {"ok": False}

    def fake_validate():
        called["ok"] = True

    monkeypatch.setattr("forgecode.core.startup.validate_prompts_or_exit", fake_validate)

    StartupValidator().validate()
    assert called["ok"] is True
