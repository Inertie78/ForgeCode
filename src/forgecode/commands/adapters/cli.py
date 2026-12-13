# commands/adapters/cli.py

"""Adaptateur ``CommandContext`` pour le transport CLI (one-shot).

``CliContext`` est volontairement minimaliste :

- ``render`` délègue à une fonction injectée (``print`` par défaut,
  ``typer.echo`` ou ``rich.print`` au branchement Étape 3).
- ``confirm`` retourne **toujours** ``True`` : en one-shot, il n'y a
  pas d'interaction possible — un handler qui demande confirmation
  doit être conçu pour ne pas en avoir besoin en CLI, ou utiliser
  un flag ``--yes`` (résolu au niveau du handler, pas du contexte).
- ``is_interactive`` retourne ``False``.

Exemple de branchement (Étape 3, futur ``cli/app.py``) ::

    import typer
    from forgecode.commands.adapters import CliContext

    ctx = CliContext(echo=typer.echo)
"""

from __future__ import annotations

from collections.abc import Callable


class CliContext:
    """``CommandContext`` pour le CLI.

    Args:
        echo: Fonction d'affichage. ``print`` par défaut. Peut être
            remplacée par ``typer.echo``, ``rich.print``, ou un fake
            de test pour capturer la sortie.
    """

    __slots__ = ("_echo",)

    def __init__(self, *, echo: Callable[[str], None] = print) -> None:
        self._echo = echo

    def render(self, text: str) -> None:
        """Affiche ``text`` via la fonction injectée."""
        self._echo(text)

    async def confirm(self, prompt: str) -> bool:  # noqa: ARG002
        """En CLI one-shot, on ne peut pas demander confirmation.

        Retourne toujours ``True``. Les handlers qui ont besoin d'un
        consentement explicite doivent exposer un flag ``--yes``
        (résolu côté CLI, avant d'appeler le handler).
        """
        return True

    def is_interactive(self) -> bool:
        """Toujours ``False`` : le CLI est one-shot."""
        return False
