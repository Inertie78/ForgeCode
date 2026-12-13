# commands/handlers/doctor.py

"""Handler de la commande ``doctor`` (CLI seulement).

Délègue à la logique existante de ``cli/commands/doctor.py`` pendant
la transition (Étape 6 supprimera ce module legacy).

**Spécificité** : ``doctor`` n'utilise pas ``ctx.render()``. Il
appelle directement ``_render_rich`` et ``_render_json`` du legacy
pour préserver la séparation stdout/stderr en mode ``--json``
(JSON sur stdout, logs Rich sur stderr). C'est acceptable parce que
``doctor`` est CLI-only (``transports={"cli"}``).

Architecture cible (post-Étape 6) :
    ``handlers/doctor.py`` contiendra la logique métier directement,
    avec un rendu transport-agnostique.
"""

from __future__ import annotations

from forgecode.commands.context import CommandContext


def doctor_handler(ctx: CommandContext, args: str) -> None:
    """Diagnostique l'environnement ForgeCode.

    Args:
        ctx: Contexte de rendu (utilisé pour ``is_interactive``).
        args: Arguments bruts. ``--json`` active la sortie JSON pure.
    """
    # Import local : évite le cycle au module-load et permet à l'Étape 6
    # de supprimer ce module sans casser l'import.
    from forgecode.cli.commands.doctor import (
        _check_extras,
        _check_llm,
        _check_memory,
        _check_permissions,
        _check_python,
        _check_runtime_deps,
        _check_venv,
        _check_workspace,
        _render_json,
        _render_rich,
    )
    from rich.console import Console

    as_json = "--json" in args.split()
    out_console = Console(stderr=as_json)

    results = [
        _check_python(),
        _check_venv(),
        _check_runtime_deps(),
        _check_extras(),
        _check_llm(),
        _check_workspace(),
        _check_memory(),
        _check_permissions(),
    ]

    if as_json:
        _render_json(results)
    else:
        _render_rich(results, out_console)

    if any(result.status == "fail" for result in results):
        raise SystemExit(1)
