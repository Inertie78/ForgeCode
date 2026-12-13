# commands/adapters/tui.py

"""Adaptateur ``CommandContext`` pour le transport TUI (interactif).

``TuiContext`` ne dépend **pas** de ``forgecode.chat.tui`` : il reçoit
un ``TuiRenderer`` (Protocol) qui abstrait le rendu. Cela permet :

- de tester les handlers TUI avec un fake renderer trivial ;
- d'implémenter ``TuiRenderer`` par le ``ChatTUI`` réel (Étape 4),
  ou par un adaptateur léger si l'interface diverge ;
- de garder ``forgecode.commands`` indépendant de Prompt Toolkit.

ADR-013 : ``TuiRenderer`` expose ``state`` (``UIState``).
ADR-016 : ``TuiRenderer`` expose ``run_objective`` (TUI only).
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class TuiRenderer(Protocol):
    """Contrat minimal qu'un handler TUI attend du renderer.

    Implémentations :
        - ``ChatTuiRenderer`` (ci-dessous) : délègue à ``ChatTUI``.
        - ``FakeRenderer`` (tests) : capture les rendus.
    """

    @property
    def state(self) -> Any:
        """État de la TUI (``UIState``)."""
        ...

    def render(self, text: str) -> None:
        """Affiche ``text`` dans le transcript TUI."""
        ...

    async def confirm(self, prompt: str) -> bool:
        """Prompt interactif, bloque jusqu'à réponse."""
        ...

    async def run_objective(self, objective: str, mode: str) -> None:
        """Lance un run autonome (TUI only)."""
        ...


class TuiContext:
    """``CommandContext`` pour la TUI.

    Args:
        renderer: Objet satisfaisant ``TuiRenderer``.
    """

    __slots__ = ("_renderer",)

    def __init__(self, renderer: TuiRenderer) -> None:
        self._renderer = renderer

    @property
    def state(self) -> Any:
        """Délègue au renderer."""
        return self._renderer.state

    def render(self, text: str) -> None:
        """Délègue au renderer."""
        self._renderer.render(text)

    async def confirm(self, prompt: str) -> bool:
        """Délègue au renderer (prompt interactif)."""
        return await self._renderer.confirm(prompt)

    def is_interactive(self) -> bool:
        """Toujours ``True`` : la TUI est interactive."""
        return True

    async def run_objective(self, objective: str, mode: str) -> None:
        """Délègue au renderer (TUI only)."""
        await self._renderer.run_objective(objective, mode)


class ChatTuiRenderer:
    """Adapte ``ChatTUI`` au Protocol ``TuiRenderer`` (ADR-009).

    Découple ``forgecode.commands`` de ``forgecode.chat.tui`` : le
    renderer est injecté dans ``ChatTUI`` via ``setup_dispatcher()``.

    Args:
        tui: Instance de ``ChatTUI`` (ou tout objet avec
            ``append_rendered(FormattedText)`` et ``state``).
    """

    __slots__ = ("_tui",)

    def __init__(self, tui: object) -> None:
        self._tui = tui

    @property
    def state(self) -> Any:
        """Expose ``ChatTUI.state`` (``UIState``)."""
        return self._tui.state  # type: ignore[attr-defined]

    def render(self, text: str) -> None:
        """Rend ``text`` via ``ChatTUI.append_rendered(render_system(...))``."""
        from forgecode.chat.tui.events.formatters import render_system

        self._tui.append_rendered(render_system(text))  # type: ignore[attr-defined]

    async def confirm(self, prompt: str) -> bool:  # noqa: ARG002
        """Prompt interactif (ADR-010 : TODO Étape 6)."""
        # TODO(Étape 6) : implémenter un vrai prompt interactif.
        return True

    async def run_objective(self, objective: str, mode: str) -> None:
        """Délègue à ``ChatTUI._run_objective`` (déjà existant)."""
        await self._tui._run_objective(objective, mode)  # type: ignore[attr-defined]
