# commands/command.py

"""Description immuable d'une commande unifiée.

Un ``Command`` est un **manifeste déclaratif** : il décrit une capacité
de ForgeCode (nom, résumé, aide longue, transports, handler) sans
contenir de logique métier. Le handler est une fonction pure
``(ctx: CommandContext, args: str) -> None | Awaitable[None]``.

Invariants (validés à la construction) :
    - ``name`` non vide, sans slash de préfixe
    - ``transports`` non vide, sous-ensemble de ``{"cli", "tui"}``
    - ``summary`` ≤ 80 caractères (contrainte d'affichage ``/help``)
    - ``aliases`` disjoints de ``{name}``
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Literal

from .context import CommandContext

#: Transports supportés par ForgeCode.
Transport = Literal["cli", "tui"]

#: Signature d'un handler : (ctx, raw_args) -> None | Awaitable[None].
CommandHandler = Callable[[CommandContext, str], Awaitable[None] | None]

#: Longueur maximale d'un ``summary`` (contrainte ``/help``).
_MAX_SUMMARY_LEN = 80


@dataclass(frozen=True, slots=True)
class Command:
    """Description immuable d'une commande ForgeCode.

    Attributes:
        name: Nom canonique sans slash ni préfixe (ex: ``"doctor"``).
            Peut être qualifié (ex: ``"memory.long-term"``).
        summary: Phrase courte (≤ 80 char) pour ``/help`` et ``--help``.
        transports: Transports exposant la commande.
        handler: Fonction ``(ctx, raw_args) -> None | Awaitable[None]``.
        help: Texte long optionnel (affiché par ``/<cmd> --help``).
        aliases: Noms alternatifs (ex: ``{"exit"}`` pour ``"quit"``).

    Example:
        >>> async def _h(ctx: CommandContext, args: str) -> None: ...
        >>> Command(
        ...     name="doctor",
        ...     summary="Diagnostique l'environnement",
        ...     transports=frozenset({"cli", "tui"}),
        ...     handler=_h,
        ... )
    """

    name: str
    summary: str
    transports: frozenset[Transport]
    handler: CommandHandler
    help: str = ""
    aliases: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        self._validate_name()
        self._validate_transports()
        self._validate_summary()
        self._validate_aliases()

    def _validate_name(self) -> None:
        if not self.name:
            raise ValueError("nom de commande vide")
        if self.name.startswith("/"):
            raise ValueError(
                f"nom {self.name!r} : ne pas préfixer par '/' (transport-agnostique)"
            )
        if " " in self.name:
            raise ValueError(f"nom {self.name!r} : pas d'espace")

    def _validate_transports(self) -> None:
        if not self.transports:
            raise ValueError(f"{self.name}: au moins un transport requis")
        if not self.transports <= {"cli", "tui"}:
            raise ValueError(
                f"{self.name}: transport inconnu {self.transports - {'cli', 'tui'}}"
            )

    def _validate_summary(self) -> None:
        if not self.summary:
            raise ValueError(f"{self.name}: summary requis")
        if len(self.summary) > _MAX_SUMMARY_LEN:
            raise ValueError(
                f"{self.name}: summary > {_MAX_SUMMARY_LEN} char "
                f"({len(self.summary)})"
            )

    def _validate_aliases(self) -> None:
        if self.name in self.aliases:
            raise ValueError(f"{self.name}: alias identique au nom")
        for alias in self.aliases:
            if not alias:
                raise ValueError(f"{self.name}: alias vide")
            if alias.startswith("/"):
                raise ValueError(
                    f"{self.name}: alias {alias!r} ne doit pas commencer par '/'"
                )
