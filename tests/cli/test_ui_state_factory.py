# tests/cli/test_ui_state_factory.py

from forgecode.chat.ui.state_factory import build_ui_state, refresh_model_panel


class DummyCfg:
    def __init__(self):
        self.temperature = 0.1
        self.max_tokens = 256


class DummyMM:
    def __init__(self):
        self._current = "m1"
        self._registry = {
            "m1": {"backend": "llm", "config": DummyCfg()}
        }


def test_build_ui_state():
    mm = DummyMM()
    ui = build_ui_state(mm)
    assert ui.model.model == "m1"
    assert ui.context.context_window > 0


def test_refresh_model_panel():
    mm = DummyMM()
    ui = build_ui_state(mm)
    mm._current = "m1"
    refresh_model_panel(ui, mm)
    assert ui.model.provider == "llm"
