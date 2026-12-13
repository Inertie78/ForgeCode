# tests/commands/conftest.py

"""Fixtures partagées pour les tests du registre de commandes."""

from __future__ import annotations

from typing import Any

import pytest

from forgecode.commands import CommandContext


class FakeContext:
    """``CommandContext`` en mémoire — capture les rendus."""

    def __init__(self, *, interactive: bool = False) -> None:
        self.rendered: list[str] = []
        self._interactive = interactive
        self.confirm_answer = True
        self._state: Any = None

    @property
    def state(self) -> Any:
        """État de session (``None`` par défaut en test)."""
        return self._state

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        self.rendered.append(f"[confirm] {prompt}")
        return self.confirm_answer

    def is_interactive(self) -> bool:
        return self._interactive

    async def run_objective(self, objective: str, mode: str) -> None:  # noqa: ARG002
        """No-op : les fakes ne lancent pas de run."""
        return None


@pytest.fixture
def fake_ctx() -> FakeContext:
    return FakeContext()


def _assert_protocol_compliance() -> None:
    ctx: CommandContext = FakeContext()
    _ = ctx.render  # noqa: B018
