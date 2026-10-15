# cli/wrappers.py

"""
Wrappers pour exposer les CLI argparse existants comme commandes typer.

Principe :
    - les CLI argparse gardent leur API ``main(argv) -> int``
    - typer transmet les args bruts via ``ctx.args``
    - aucune duplication de logique de parsing
"""

from __future__ import annotations

from typing import Callable, Sequence

import typer


def wrap_argparse_cli(
    main_func: Callable[[Sequence[str] | None], int],
    name: str,
    help_text: str = "",
) -> Callable[[typer.Context], None]:
    """
    Transforme un ``main(argv) -> int`` (argparse) en commande typer.

    Args:
        main_func: fonction ``main(argv) -> int`` du CLI argparse.
        name: nom de la commande typer (ex: "benchmark").
        help_text: texte d'aide affiché par ``forge <name> --help``.

    Returns:
        Une fonction utilisable avec ``app.command(name=name)(...)``.
    """

    def _cmd(
        ctx: typer.Context,
        show_help: bool = typer.Option(
            False,
            "--help",
            "-h",
            help="Afficher l'aide du CLI sous-jacent.",
            is_eager=True,
        ),
    ) -> None:
        argv = list(ctx.args)
        if show_help:
            argv.append("--help")
        raise typer.Exit(main_func(argv))

    _cmd.__name__ = f"cmd_{name}"
    _cmd.__doc__ = help_text or f"Wrapper pour {name}."
    return _cmd
