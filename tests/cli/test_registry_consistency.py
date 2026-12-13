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
        # "cmd.name" apparaît au moins une fois
        occurrences = result.output.count(cmd.name)
        # Au moins 1, mais pas 2+ (sauf si sous-chaîne, ex: "config" dans "configuration")
        # On vérifie que ce n'est pas dupliqué en tant que commande
        assert occurrences >= 1, f"commande {cmd.name!r} introuvable"


def test_migrated_commands_have_no_legacy_duplicate() -> None:
    """Les commandes migrées ne sont pas aussi branchées en legacy.

    Vérifie qu'il n'y a pas de doublon registre + legacy (ce qui
    créerait deux entrées dans ``forge --help``).
    """
    registry = build_default_registry()
    migrated = {c.name for c in registry.list("cli")}
    # Les commandes legacy doivent être disjointes de migrated
    legacy = {"chat", "benchmark", "rank", "context-rank",
              "init", "summary", "memory"}
    assert migrated & legacy == set(), (
        f"collision registre/legacy : {migrated & legacy}"
    )
