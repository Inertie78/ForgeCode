# tests/cli/test_chat_modes.py

import pytest
from forgecode.chat.core.chat_modes import handle_auto_mode, handle_normal_mode
from forgecode.agents.core.base_agent import AgentContext


class DummyModel:
    def build_request(self, **k):
        return {}

    async def stream_completion(self, req):
        yield "x"

    def get_stats(self):
        return {
            "total_tokens": 10,
            "context_window": 2048,
            "completion_tokens": 5,
        }


class DummyMM:
    def __init__(self):
        self._current = "dummy"
        self._registry = {
            "dummy": {
                "backend": "dummy-backend",
                "config": type(
                    "Cfg", (), {"temperature": 0.0, "max_tokens": 0}
                )(),
            }
        }

    def get_current(self):
        # comme le vrai ModelManager : renvoie un NOM
        return "dummy"

    def get(self, name):
        # renvoie un modèle utilisable par handle_normal_mode
        return DummyModel()



class DummyRenderer:
    def __init__(self):
        self.messages = []
        self.chat_scroll = 0
        self.started = False
        self.updates = []
        self.ended = None

    def render_layout(self, ui):
        pass

    def render_user_message(self, m):
        self.messages.append(("user", m))

    # utilisés par StreamRenderer (cli/streaming.py)
    def start_stream_message(self):
        self.started = True

    def update_stream_message(self, buffer):
        self.updates.append(buffer)

    def end_stream_message(self, buffer):
        self.ended = buffer


@pytest.mark.asyncio
async def test_handle_normal_mode(monkeypatch):
    from forgecode.chat.ui.state_factory import build_ui_state

    mm = DummyMM()
    ui = build_ui_state(mm)
    renderer = DummyRenderer()
    ctx = type("C", (), {"model_manager": mm})

    await handle_normal_mode("hi", renderer, ui, ctx, mm)

    # le test attend que handle_normal_mode mette à jour les stats
    assert ui.context.tokens_used == 10
