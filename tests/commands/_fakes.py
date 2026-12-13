# tests/commands/_fakes.py

"""Fakes partagés pour les tests de handlers."""

from __future__ import annotations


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
