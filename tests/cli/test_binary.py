# tests/cli/test_binary.py

"""Tests du binaire ``forge`` en subprocess (détecte les ImportError).

Différence avec ``CliRunner`` :
    - ``CliRunner`` importe ``app`` directement → rate les problèmes
      d'import du point d'entrée (ex: ``main`` manquant).
    - ``subprocess`` lance le vrai binaire installé → détecte tout.

Ce fichier couvre les bugs détectés en Étape 3b (ImportError sur main).
"""

from __future__ import annotations

import subprocess
import sys

import pytest
import shutil


def _run_forge(*args: str) -> subprocess.CompletedProcess[str]:
    """Lance ``forge`` avec les args donnés via ``python -m``."""
    return subprocess.run(
        [sys.executable, "-m", "forgecode.cli.app", *args],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,  # on gère les exit codes manuellement
    )


def test_forge_binary_help() -> None:
    """``forge --help`` s'exécute sans ImportError."""
    result = _run_forge("--help")
    assert result.returncode == 0, result.stderr
    assert "ForgeCode" in result.stdout


def test_forge_binary_version() -> None:
    """``forge version`` retourne la version."""
    result = _run_forge("version")
    assert result.returncode == 0, result.stderr
    assert "ForgeCode" in result.stdout
    assert "Python" in result.stdout


def test_forge_binary_config() -> None:
    """``forge config`` fonctionne."""
    result = _run_forge("config")
    assert result.returncode == 0, result.stderr
    assert "Configuration ForgeCode" in result.stdout


def test_forge_binary_sandbox() -> None:
    """``forge sandbox`` fonctionne."""
    result = _run_forge("sandbox")
    assert result.returncode == 0, result.stderr
    assert "Permissions sandbox" in result.stdout


def test_forge_binary_doctor_json() -> None:
    """``forge doctor --json`` produit du JSON valide sur stdout."""
    import json
    result = _run_forge("doctor", "--json")
    assert result.returncode in (0, 1), result.stderr
    data = json.loads(result.stdout)
    assert "checks" in data
    assert "summary" in data


def test_forge_binary_no_args_launches_tui(monkeypatch: pytest.MonkeyPatch) -> None:
    """``forge`` sans argument lance la TUI (mais on ne peut pas l'exécuter).

    On vérifie juste que le callback racine est appelé — on mock
    ``_launch_tui`` pour ne pas bloquer.
    """
    # Ce test est délicat : on ne veut pas lancer la TUI en subprocess.
    # On skip et on teste le callback en isolation si besoin.
    pytest.skip("Lance la TUI réelle — testé indirectement via CliRunner")

def test_forge_installed_binary() -> None:
    """Le binaire ``forge`` installé (wrapper pip) fonctionne."""
    forge = shutil.which("forge")
    if forge is None:
        pytest.skip("``forge`` non installé dans le PATH")
    result = subprocess.run(
        [forge, "version"],
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "ForgeCode" in result.stdout
