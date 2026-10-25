# tests/cli/test_ui_state_factory.py

from forgecode.chat.ui.state_factory import build_ui_state, refresh_model_panel


class DummyCfg:
    def __init__(self):
        self.temperature = 0.1
        self.max_tokens = 256


class DummyMM:
    """
    Mock de ModelManager exposant l'API publique utilisée par
    state_factory.py :
        - get_current() -> str | None
        - get_current_entry() -> dict | None

    Les anciens attributs _current/_registry (privés) ne sont plus
    utilisés par state_factory.py et ne sont donc plus nécessaires.
    """

    def __init__(self, name: str = "m1", backend: str = "llm"):
        self._name = name
        self._entry = {
            "backend": backend,
            "config": DummyCfg(),
        }

    # API publique simulée
    def get_current(self) -> str | None:
        return self._name

    def get_current_entry(self) -> dict | None:
        return self._entry


def test_build_ui_state():
    mm = DummyMM()
    ui = build_ui_state(mm)
    assert ui.model.model == "m1"
    assert ui.model.provider == "llm"
    assert ui.model.temperature == 0.1
    assert ui.model.max_tokens == 256
    assert ui.context.context_window > 0


def test_refresh_model_panel():
    mm = DummyMM()
    ui = build_ui_state(mm)
    # Changer le modèle courant via l'API publique
    mm._name = "m2"
    mm._entry = {"backend": "ollama", "config": DummyCfg()}
    refresh_model_panel(ui, mm)
    assert ui.model.model == "m2"
    assert ui.model.provider == "ollama"


def test_refresh_model_panel_no_current():
    """Vérifie le fallback quand aucun modèle n'est configuré."""
    class EmptyMM:
        def get_current(self):
            raise RuntimeError("No current model set")
        def get_current_entry(self):
            raise RuntimeError("No current model set")

    ui = build_ui_state(EmptyMM())
    assert ui.model.model == "unknown"
    assert ui.model.provider == "unknown"
    assert ui.model.temperature == 0
    assert ui.model.max_tokens == 0
