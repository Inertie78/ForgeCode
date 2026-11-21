# tests/cli/commands/test_init.py

"""Tests du wizard ``forgecode init``."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from forgecode.cli.app import app

runner = CliRunner()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _read_config(project_root: Path) -> dict:
    """Lit le config.json écrit par le wizard."""
    config_path = project_root / ".forgecode" / "config.json"
    assert config_path.exists(), f"config introuvable : {config_path}"
    return json.loads(config_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Tests --yes
# ---------------------------------------------------------------------------


def test_init_yes_applies_defaults(tmp_path: Path) -> None:
    """--yes applique les défauts sans prompt."""
    result = runner.invoke(app, ["init", "--yes", str(tmp_path)])
    assert result.exit_code == 0, result.stdout

    config = _read_config(tmp_path)
    assert config == {
        "workspace": "workspace",
        "memory_enabled": False,
        "confirmations_enabled": True,
    }


def test_init_yes_creates_forgecode_dir(tmp_path: Path) -> None:
    """Le dossier .forgecode/ est créé."""
    runner.invoke(app, ["init", "--yes", str(tmp_path)])
    assert (tmp_path / ".forgecode").is_dir()


def test_init_yes_is_idempotent(tmp_path: Path) -> None:
    """Deux exécutions de --yes écrasent sans erreur."""
    runner.invoke(app, ["init", "--yes", str(tmp_path)])
    first = _read_config(tmp_path)

    result = runner.invoke(app, ["init", "--yes", str(tmp_path)])
    assert result.exit_code == 0
    assert _read_config(tmp_path) == first


# ---------------------------------------------------------------------------
# Détection config existante
# ---------------------------------------------------------------------------


def test_init_detects_existing_config_with_yes(tmp_path: Path) -> None:
    """--yes écrase une config existante."""
    config_dir = tmp_path / ".forgecode"
    config_dir.mkdir()
    (config_dir / "config.json").write_text(
        '{"old": true}', encoding="utf-8"
    )

    result = runner.invoke(app, ["init", "--yes", str(tmp_path)])
    assert result.exit_code == 0

    config = _read_config(tmp_path)
    assert "old" not in config
    assert config["workspace"] == "workspace"


def test_init_aborts_on_existing_config_without_yes(
    tmp_path: Path,
) -> None:
    """Sans --yes, refuser d'écraser annule l'opération."""
    config_dir = tmp_path / ".forgecode"
    config_dir.mkdir()
    original = '{"old": true}'
    (config_dir / "config.json").write_text(original, encoding="utf-8")

    # Réponse "non" à la question "Écraser ?"
    result = runner.invoke(
        app,
        ["init", str(tmp_path)],
        input="n\n",
    )
    assert result.exit_code == 0
    assert (config_dir / "config.json").read_text(encoding="utf-8") == original


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def test_init_rejects_nonexistent_dir(tmp_path: Path) -> None:
    """Un project_root inexistant retourne 1."""
    bogus = tmp_path / "does-not-exist"
    result = runner.invoke(app, ["init", "--yes", str(bogus)])
    assert result.exit_code == 1


# ---------------------------------------------------------------------------
# Tests interactifs
# ---------------------------------------------------------------------------


def test_init_interactive_full_flow(tmp_path: Path) -> None:
    """Parcours interactif complet."""
    # Réponses : workspace, mémoire, confirmations, confirmation finale
    inputs = "my-workspace\ny\nn\ny\n"
    result = runner.invoke(
        app,
        ["init", str(tmp_path)],
        input=inputs,
    )
    assert result.exit_code == 0, result.stdout

    config = _read_config(tmp_path)
    assert config["workspace"] == "my-workspace"
    assert config["memory_enabled"] is True
    assert config["confirmations_enabled"] is False
