# commands/adapters/tui.py

"""Adaptateur ``CommandContext`` pour le transport TUI (interactif).

``TuiContext`` ne dépend **pas** de ``forgecode.chat.tui`` : il reçoit
un ``TuiRenderer`` (Protocol) qui abstrait le rendu. Cela permet :

- de tester les handlers TUI avec un fake renderer trivial ;
- d'implémenter ``TuiRenderer`` par le ``ChatTUI`` réel (Étape 4),
  ou par un adaptateur léger si l'interface diverge ;
- de garder ``forgecode.commands`` indépendant de Prompt Toolkit.

Le contrat ``TuiRenderer`` est volontairement **minimal** (2 méthodes) :
c'est le plus petit dénominateur commun dont un handler a besoin.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class TuiRenderer(Protocol):
    """Contrat minimal qu'un handler TUI attend du renderer.

    Implémentations :
        - ``ChatTuiRenderer`` (Étape 4) : délègue à ``ChatTUI``.
        - ``FakeRenderer`` (tests) : capture les rendus.
    """

    def render(self, text: str) -> None:
        """Affiche ``text`` dans le transcript TUI (markup Rich possible)."""
        ...

    async def confirm(self, prompt: str) -> bool:
        """Prompt interactif, bloque jusqu'à réponse de l'utilisateur."""
        ...


class TuiContext:
    """``CommandContext`` pour la TUI.

    Args:
        renderer: Objet satisfaisant ``TuiRenderer``. Le ``ChatTUI``
            réel (ou son adaptateur) est injecté à l'Étape 4.
    """

    __slots__ = ("_renderer",)

    def __init__(self, renderer: TuiRenderer) -> None:
        self._renderer = renderer

    def render(self, text: str) -> None:
        """Délègue au renderer."""
        self._renderer.render(text)

    async def confirm(self, prompt: str) -> bool:
        """Délègue au renderer (prompt interactif)."""
        return await self._renderer.confirm(prompt)

    def is_interactive(self) -> bool:
        """Toujours ``True`` : la TUI est interactive."""
        return True
