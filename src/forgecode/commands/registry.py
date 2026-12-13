# commands/registry.py

"""Registre de commandes unifié.

``CommandRegistry`` indexe les ``Command`` par nom canonique, résout
les alias, et expose ``list(transport)`` pour générer les helps
(``forge --help`` et ``/help``) depuis une source unique.

Invariants (validés à l'enregistrement) :
    - Un nom canonique est unique.
    - Un alias ne collisionne ni avec un nom, ni avec un autre alias.
    - Un alias ne peut pas être enregistré avant son nom cible.
"""

from __future__ import annotations

from collections.abc import Iterable

from .command import Command, Transport


class CommandRegistry:
    """Index ``name -> Command`` avec résolution d'alias.

    Example:
        >>> reg = CommandRegistry()
        >>> reg.register(Command(name="doctor", ...))  # doctest: +SKIP
        >>> reg.get("doctor") is not None               # doctest: +SKIP
        True
    """

    __slots__ = ("_commands", "_aliases")

    def __init__(self) -> None:
        self._commands: dict[str, Command] = {}
        self._aliases: dict[str, str] = {}

    # registry.py — remplacer register() par :

    def register(self, cmd: Command) -> None:
        """Enregistre ``cmd``.

        Raises:
            ValueError: nom déjà pris, alias déjà pris, ou collision.
        """
        if cmd.name in self._commands:
            raise ValueError(f"commande déjà enregistrée : {cmd.name}")
        if cmd.name in self._aliases:
            raise ValueError(
                f"nom {cmd.name!r} déjà utilisé comme alias de "
                f"{self._aliases[cmd.name]!r}"
            )
        self._validate_aliases(cmd)
        self._commands[cmd.name] = cmd
        for alias in cmd.aliases:
            self._aliases[alias] = cmd.name

    def _validate_aliases(self, cmd: Command) -> None:
        """Vérifie que chaque alias de ``cmd`` est libre."""
        for alias in cmd.aliases:
            if alias in self._commands:
                raise ValueError(
                    f"alias {alias!r} de {cmd.name!r} collisionne avec "
                    f"la commande {alias!r}"
                )
            if alias in self._aliases:
                raise ValueError(
                    f"alias {alias!r} de {cmd.name!r} déjà pris par "
                    f"{self._aliases[alias]!r}"
                )

    def get(self, name: str) -> Command | None:
        """Résout ``name`` (canonique ou alias) vers un ``Command``."""
        canon = self._aliases.get(name, name)
        return self._commands.get(canon)

    def list(self, transport: Transport) -> list[Command]:
        """Commandes disponibles pour ``transport``, triées par nom."""
        return sorted(
            (c for c in self._commands.values() if transport in c.transports),
            key=lambda c: c.name,
        )

    def all(self) -> Iterable[Command]:
        """Itère sur toutes les commandes (ordre d'enregistrement)."""
        return tuple(self._commands.values())

    def __contains__(self, name: str) -> bool:
        return self.get(name) is not None

    def __len__(self) -> int:
        return len(self._commands)
