# tests/cli/commands/test_doctor.py

"""Tests de ``forgecode doctor``."""

from __future__ import annotations

import json
import sys

from typer.testing import CliRunner

from forgecode.cli.app import app

runner = CliRunner()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _invoke_json() -> tuple[int, dict]:
    """Invoque ``doctor --json`` et parse le JSON de stdout."""
    result = runner.invoke(app, ["doctor", "--json"])
    payload = json.loads(result.stdout)
    return result.exit_code, payload


# ---------------------------------------------------------------------------
# Sortie Rich
# ---------------------------------------------------------------------------


def test_doctor_rich_output() -> None:
    """La sortie Rich affiche tous les checks."""
    result = runner.invoke(app, ["doctor"])
    assert "ForgeCode Doctor" in result.stdout
    assert "Python" in result.stdout
    assert "Venv" in result.stdout
    assert "Dépendances runtime" in result.stdout
    assert "Extras" in result.stdout
    assert "Backend LLM" in result.stdout
    assert "Workspace" in result.stdout
    assert "Mémoire" in result.stdout
    assert "Permissions" in result.stdout


# ---------------------------------------------------------------------------
# Sortie JSON
# ---------------------------------------------------------------------------


def test_doctor_json_output() -> None:
    """--json produit du JSON valide sur stdout."""
    exit_code, payload = _invoke_json()
    assert "checks" in payload
    assert "summary" in payload
    assert len(payload["checks"]) == 8
    assert sum(payload["summary"].values()) == 8
    # exit_code cohérent
    assert (exit_code == 1) == (payload["summary"]["fail"] > 0)


def test_doctor_json_pure() -> None:
    """stdout ne contient que du JSON (pas de logs Rich)."""
    result = runner.invoke(app, ["doctor", "--json"])
    # stdout ne contient QUE le JSON
    json.loads(result.stdout)  # lève si non-JSON
    assert result.stdout.lstrip().startswith("{")
    # stderr peut contenir les logs Rich (tableau, warnings, etc.)
    # → on ne l'assert pas


def test_doctor_json_has_8_checks() -> None:
    """Les 8 checks attendus sont présents."""
    _, payload = _invoke_json()
    names = {c["name"] for c in payload["checks"]}
    assert names == {
        "Python",
        "Venv",
        "Dépendances runtime",
        "Extras",
        "Backend LLM",
        "Workspace",
        "Mémoire",
        "Permissions",
    }


# ---------------------------------------------------------------------------
# Checks individuels
# ---------------------------------------------------------------------------


def test_doctor_python_3_11_ok() -> None:
    """Python 3.11 est détecté comme OK."""
    _, payload = _invoke_json()
    python_check = next(
        c for c in payload["checks"] if c["name"] == "Python"
    )
    assert python_check["status"] == "ok"
    assert "3.11" in python_check["message"]


def test_doctor_venv_matches_environment() -> None:
    """Le check Venv reflète l'environnement d'exécution.

    En local (``pytest`` depuis ``.venv``), un venv est actif →
    ``ok``. En CI (GitHub Actions, Docker, etc.), le python système
    est utilisé directement → ``warn``. Le test vérifie que le
    check est **cohérent** avec l'environnement, pas qu'il est
    toujours ``ok``.
    """
    _, payload = _invoke_json()
    venv_check = next(
        c for c in payload["checks"] if c["name"] == "Venv"
    )

    in_venv = sys.prefix != sys.base_prefix
    if in_venv:
        assert venv_check["status"] == "ok"
        assert sys.prefix in venv_check["message"]
    else:
        assert venv_check["status"] == "warn"
        assert "Aucun venv actif" in venv_check["message"]


def test_doctor_permissions_ok() -> None:
    """SandboxManager bloque bien les path traversals."""
    _, payload = _invoke_json()
    perms = next(
        c for c in payload["checks"] if c["name"] == "Permissions"
    )
    assert perms["status"] == "ok"


# ---------------------------------------------------------------------------
# Code retour
# ---------------------------------------------------------------------------


def test_doctor_exit_code_consistent() -> None:
    """Le code retour est 1 ssi au moins un fail."""
    exit_code, payload = _invoke_json()
    has_fail = payload["summary"]["fail"] > 0
    assert (exit_code == 1) == has_fail
