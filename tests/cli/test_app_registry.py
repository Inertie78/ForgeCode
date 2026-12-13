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
    for name in ("version", "config", "sandbox", "chat", "doctor",
                 "summary"):
        assert name in result.output, f"{name} manquant"


def test_forge_help_keeps_legacy_commands() -> None:
    """``forge --help`` conserve les commandes legacy."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    # chat/summary/doctor/version/config/sandbox sont maintenant dans le
    # registre. Seuls benchmark, rank, context-rank, init, memory sont legacy.
    for name in ("benchmark", "rank", "context-rank", "init", "memory"):
        assert name in result.output, f"{name} manquant"


def test_forge_doctor_via_registry() -> None:
    """``forge doctor`` est servi par le registre (et non par legacy)."""
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code in (0, 1), result.output
    assert "ForgeCode Doctor" in result.output or "Python" in result.output


def test_forge_doctor_json_via_registry() -> None:
    """``forge doctor --json`` produit du JSON valide."""
    result = runner.invoke(app, ["doctor", "--json"])
    assert result.exit_code in (0, 1), result.output
    data = json.loads(result.output)
    assert "checks" in data
    assert "summary" in data
