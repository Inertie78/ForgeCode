# tests/cli/test_smoke_migrated.py

"""Tests de fumée : les commandes migrées répondent à ``--help``."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from forgecode.cli.app import app
from forgecode.commands import build_default_registry

runner = CliRunner()

#: Commandes migrées au registre (doivent avoir ``--help``)
MIGRATED_CLI_COMMANDS = [
    c.name for c in build_default_registry().list("cli")
]


@pytest.mark.parametrize("command", MIGRATED_CLI_COMMANDS)
def test_migrated_command_help(command: str) -> None:
    """``forge <cmd> --help`` s'exécute sans crash (Typer gère)."""
    result = runner.invoke(app, [command, "--help"])
    assert result.exit_code == 0, (
        f"forge {command} --help a échoué : {result.output}"
    )
    assert "Usage:" in result.output


@pytest.mark.parametrize("command", MIGRATED_CLI_COMMANDS)
def test_migrated_command_runs_without_args(command: str) -> None:
    """``forge <cmd>`` (sans args) s'exécute sans crash.

    Les commandes migrées acceptent 0 ou plusieurs args bruts.
    On ne vérifie pas la sortie, juste l'absence de crash Python.
    """
    result = runner.invoke(app, [command])
    # exit_code 0 ou 1 selon l'environnement, mais PAS 2 (usage error)
    assert result.exit_code in (0, 1), (
        f"forge {command} a échoué (exit {result.exit_code}) : {result.output}"
    )
