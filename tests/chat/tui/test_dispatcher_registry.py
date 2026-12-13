# tests/chat/tui/test_dispatcher_registry.py

"""Tests du SlashDispatcher lisant le registre unifié (Étape 4b)."""

from __future__ import annotations

from forgecode.chat.tui.commands.dispatch import SlashDispatcher
from forgecode.commands import Command, CommandRegistry
from forgecode.commands.specs import config, sandbox, version
from tests.chat.tui._fakes import FakeTUI


class _FakeRenderer:
    def __init__(self) -> None:
        from forgecode.chat.tui.layout.status_bar import UIState
        self.rendered: list[str] = []
        self.state = UIState()

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        return True

def _make_tui() -> tuple[FakeTUI, _FakeRenderer]:
    tui = FakeTUI()
    renderer = _FakeRenderer()
    tui._renderer = renderer  # type: ignore[attr-defined]
    return tui, renderer


def _registry_with(*modules: object) -> CommandRegistry:
    reg = CommandRegistry()
    for mod in modules:
        reg.register(mod.COMMAND)  # type: ignore[attr-defined]
    return reg


async def test_dispatcher_uses_registry_first() -> None:
    """Une commande dans le registre est servie par le registre."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=_registry_with(version))
    await dispatcher.handle("/version")
    assert any("ForgeCode" in line for line in renderer.rendered)


async def test_dispatcher_falls_back_to_legacy() -> None:
    """Une commande non migrée utilise la route legacy."""
    tui, _ = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=_registry_with(version))
    await dispatcher.handle("/help")
    # /help n'est pas dans le registre → route legacy
    assert tui.rendered  # au moins un rendu
    text = tui.rendered_text()
    assert "Commandes disponibles" in text


async def test_dispatcher_handles_unknown() -> None:
    """Commande inconnue → message d'erreur."""
    tui, _ = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=_registry_with(version))
    await dispatcher.handle("/nope")
    text = tui.rendered_text()
    assert "commande inconnue" in text


async def test_doctor_not_available_in_tui() -> None:
    """``doctor`` est CLI-only → non accessible en TUI."""
    from forgecode.commands.specs import doctor
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=_registry_with(doctor))
    await dispatcher.handle("/doctor")
    # doctor.transports == {"cli"} → dispatcher TUI l'ignore
    # puis fallback legacy (pas de doctor) → commande inconnue
    text = tui.rendered_text()
    assert "commande inconnue" in text
    # Vérifier explicitement que le handler doctor n'a PAS été appelé
    assert "ForgeCode Doctor" not in "\n".join(renderer.rendered)


async def test_registry_sandbox_works_in_tui() -> None:
    """``sandbox`` (transports cli+tui) est accessible en TUI."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=_registry_with(sandbox))
    await dispatcher.handle("/sandbox")
    assert any("Permissions sandbox" in line for line in renderer.rendered)


async def test_registry_config_works_in_tui() -> None:
    """``config`` (transports cli+tui) est accessible en TUI."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=_registry_with(config))
    await dispatcher.handle("/config")
    assert any("Configuration ForgeCode" in line for line in renderer.rendered)


async def test_system_exit_caught_in_tui() -> None:
    """``SystemExit`` d'un handler est capturé (ADR-012)."""
    async def _raising_handler(ctx: object, args: str) -> None:  # noqa: ARG001
        raise SystemExit(1)

    cmd = Command(
        name="boom",
        summary="handler qui crash",
        transports=frozenset({"tui"}),
        handler=_raising_handler,
    )
    reg = CommandRegistry()
    reg.register(cmd)

    tui, _ = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=reg)
    # Ne doit PAS lever SystemExit
    await dispatcher.handle("/boom")
    # La TUI n'est pas tuée (on arrive ici)
    assert True
