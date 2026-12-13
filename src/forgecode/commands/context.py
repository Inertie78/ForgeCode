# commands/context.py

"""Abstraction du rendu côté transport (CLI vs TUI).

Un ``CommandContext`` est un **Protocol** : les handlers reçoivent un
objet qui satisfait ce contrat sans jamais connaître le transport réel.
C'est ce qui rend les handlers testables en isolation (fakes triviaux)
et transport-agnostiques.

ADR-013 : le Protocol expose ``state`` (état de session, ``None`` en
CLI one-shot, ``UIState`` en TUI).
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CommandContext(Protocol):
    """Contrat minimal exposé aux handlers de commandes.

    Implémentations :
        - ``CliContext`` (``adapters/cli.py``) : ``typer.echo``,
          ``confirm`` toujours ``True``, ``is_interactive`` = ``False``,
          ``state`` = ``None`` (pas d'état en CLI one-shot).
        - ``TuiContext`` (``adapters/tui.py``) : rendu Rich dans le
          transcript, ``confirm`` = prompt interactif, ``is_interactive``
          = ``True``, ``state`` = ``UIState`` de la TUI.

    Les handlers ne doivent **jamais** importer ``typer``, ``rich`` ou
    ``prompt_toolkit`` — uniquement ce Protocol.
    """

    @property
    def state(self) -> Any:
        """État de la session (``UIState`` en TUI, ``None`` en CLI)."""
        ...

    def render(self, text: str) -> None:
        """Affiche ``text`` (markup transport-spécifique)."""
        ...

    async def confirm(self, prompt: str) -> bool:
        """Demande confirmation.

        CLI : retourne toujours ``True`` (one-shot, pas d'interaction).
        TUI : prompt interactif, bloque jusqu'à réponse.
        """
        ...

    def is_interactive(self) -> bool:
        """``True`` en TUI, ``False`` en CLI."""
        ...
