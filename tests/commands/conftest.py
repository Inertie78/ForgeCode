# tests/commands/conftest.py

"""Fixtures partagées pour les tests du registre de commandes."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from forgecode.commands import CommandContext


class FakeContext:
    """``CommandContext`` en mémoire — capture les rendus."""

    def __init__(self, *, interactive: bool = False) -> None:
        self.rendered: list[str] = []
        self._interactive = interactive
        self.confirm_answer = True

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        self.rendered.append(f"[confirm] {prompt}")
        return self.confirm_answer

    def is_interactive(self) -> bool:
        return self._interactive


@pytest.fixture
def fake_ctx() -> FakeContext:
    return FakeContext()


@pytest.fixture
async def _noop_ctx() -> AsyncIterator[None]:
    """Force le mode async pytest si nécessaire."""
    yield None


#: Vérifie que FakeContext satisfait bien le Protocol.
def _assert_protocol_compliance() -> None:
    ctx: CommandContext = FakeContext()
    _ = ctx.render  # noqa: B018
