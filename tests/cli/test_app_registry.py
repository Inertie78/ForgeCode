# tests/cli/test_app_registry.py

"""Tests d'intégration : CLI + registre unifié (Étape 3b)."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from forgecode.cli.app import app

runner = CliRunner()


def test_forge_version_via_registry() -> None:
    """``forge version`` est servi par le registre."""
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0, result.output
    assert "ForgeCode" in result.output
    assert "Python" in result.output


def test_forge_config_via_registry() -> None:
    """``forge config`` (sans option) est servi par le registre."""
    result = runner.invoke(app, ["config"])
    assert result.exit_code == 0, result.output
    assert "Configuration ForgeCode :" in result.output


def test_forge_config_json_via_registry() -> None:
    """``forge config --json`` produit du JSON valide."""
    result = runner.invoke(app, ["config", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert isinstance(data, dict)
    assert len(data) > 0


def test_forge_sandbox_via_registry() -> None:
    """``forge sandbox`` est nouveau en CLI, servi par le registre."""
    result = runner.invoke(app, ["sandbox"])
    assert result.exit_code == 0, result.output
    assert "Permissions sandbox :" in result.output


def test_forge_help_lists_migrated_commands() -> None:
    """``forge --help`` liste les commandes migrées."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    for name in ("version", "config", "sandbox"):
        assert name in result.output


def test_forge_help_keeps_legacy_commands() -> None:
    """``forge --help`` conserve les commandes legacy."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    for name in ("chat", "benchmark", "rank", "context-rank",
                 "init", "memory", "summary", "doctor"):
        assert name in result.output
