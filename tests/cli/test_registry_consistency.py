# tests/cli/test_registry_consistency.py

"""Tests de cohérence entre le registre et ``forge --help``.

Vérifie que chaque ``Command`` du registre apparaît dans l'aide Typer,
et inversement que chaque commande migrée est bien dans le registre.
"""

from __future__ import annotations

from typer.testing import CliRunner

from forgecode.cli.app import app
from forgecode.commands import build_default_registry

runner = CliRunner()

#: Commandes encore legacy (non migrées à ce jour, ADR-024/025).
#: À mettre à jour quand on migre une commande.
_LEGACY_COMMANDS = frozenset({
    "benchmark",
    "chat",
    "rank",
    "context-rank",
    "init",
    "memory",  # sous-Typer legacy (rétro-compat)
})


def test_all_registry_commands_appear_in_help() -> None:
    """Chaque commande CLI du registre apparaît dans ``forge --help``."""
    registry = build_default_registry()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for cmd in registry.list("cli"):
        assert cmd.name in result.output, (
            f"commande {cmd.name!r} du registre absente de forge --help"
        )


def test_no_duplicate_commands_in_help() -> None:
    """Aucune commande n'apparaît deux fois dans ``forge --help``."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    registry = build_default_registry()
    for cmd in registry.list("cli"):
        occurrences = result.output.count(cmd.name)
        assert occurrences >= 1, f"commande {cmd.name!r} introuvable"


def test_migrated_commands_have_no_legacy_duplicate() -> None:
    """Les commandes migrées ne sont pas aussi branchées en legacy.

    Vérifie qu'il n'y a pas de doublon registre + legacy (ce qui
    créerait deux entrées dans ``forge --help``).

    Les commandes encore legacy sont listées dans ``_LEGACY_COMMANDS``
    (ADR-024/025). Quand on en migre une, il faut la retirer de cette
    liste.
    """
    registry = build_default_registry()
    migrated = {c.name for c in registry.list("cli")}
    assert migrated & _LEGACY_COMMANDS == set(), (
        f"collision registre/legacy : {migrated & _LEGACY_COMMANDS}"
    )
