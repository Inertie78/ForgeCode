# tests/core/test_startup.py

import pytest
import forgecode.core.startup

def test_startup_validation(monkeypatch):
    def fake_validate():
        raise SystemExit(1)

    monkeypatch.setattr(forgecode.core.startup, "validate_prompts_or_exit", fake_validate)

    with pytest.raises(SystemExit):
        forgecode.core.startup.validate_prompts_or_exit()
