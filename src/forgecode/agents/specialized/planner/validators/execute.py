# agents/specialized/planner/validators/execute.py

"""
Validator pour les steps d'exécution.

Responsabilité unique : normaliser un step de type 'execute'.

RÈGLES DE NORMALISATION
-----------------------
1. `tool == "run_tests"` :
   → Conserver tel quel, avec `path`, `timeout`, `max_output`.

2. `tool == "run_command"` avec `command` :
   → Conserver la commande telle quelle.

3. `tool == "run_command"` avec commande pytest/unittest :
   → Convertir en `run_tests` avec extraction du path si possible.

4. `tool == "run_command"` sans commande :
   → Conserver un step d'erreur EXPLICITE (pas de placeholder silencieux).

5. `tool` absent :
   → Traiter comme `run_command`.
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    DEFAULT_MAX_OUTPUT,
    DEFAULT_TIMEOUT,
    DEFAULT_PATH,
)


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

# Préfixes de commandes reconnues comme des lancements de tests
_TEST_COMMAND_PREFIXES: tuple[str, ...] = (
    "pytest",
    "python -m pytest",
    "python -m unittest",
    "python -m nose",
    "tox",
    "nox",
)

# Options pytest qui ne sont pas des chemins
_PYTEST_OPTIONS_WITHOUT_PATH: tuple[str, ...] = (
    "--version",
    "--help",
    "-h",
    "-V",
    "--collect-only",
    "--co",
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_execute(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalise un step execute.

    Conserve `run_tests` tel quel. Convertit les commandes pytest
    explicites en `run_tests`. Rejette les commandes vides avec un
    message d'erreur explicite (pas de placeholder silencieux).

    Args:
        step: Step à normaliser

    Returns:
        Step normalisé
    """
    tool = step.get("tool", "run_command")

    if tool == "run_tests":
        return _validate_run_tests(step)

    if tool == "run_command":
        return _validate_run_command(step)

    # Tool inconnu → on traite comme run_command
    return _validate_run_command(step)


# ---------------------------------------------------------------------------
# RUN_TESTS
# ---------------------------------------------------------------------------

def _validate_run_tests(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Conserve un step run_tests tel quel.

    Le tool `run_tests` a ses propres arguments (`path`, `timeout`,
    `max_output`). Il ne doit PAS être converti en `run_command`.
    """
    return {
        "type": "execute",
        "tool": "run_tests",
        "path": step.get("path", DEFAULT_PATH),
        "timeout": _coerce_int(
            step.get("timeout"),
            DEFAULT_TIMEOUT,
        ),
        "max_output": _coerce_int(
            step.get("max_output"),
            DEFAULT_MAX_OUTPUT,
        ),
    }


# ---------------------------------------------------------------------------
# RUN_COMMAND
# ---------------------------------------------------------------------------

def _validate_run_command(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalise un step run_command.

    - Si la commande est vide → step d'erreur explicite.
    - Si la commande est un lancement de tests → conversion run_tests.
    - Sinon → conservation telle quelle.
    """
    command = _extract_command(step)

    # Cas 1 : commande vide → erreur explicite
    if not command:
        return _build_missing_command_error(step)

    # Cas 2 : commande de test → convertir en run_tests
    if _is_test_command(command):
        return _convert_to_run_tests(step, command)

    # Cas 3 : commande normale → conserver
    return {
        "type": "execute",
        "tool": "run_command",
        "command": command,
        "timeout": _coerce_int(
            step.get("timeout"),
            DEFAULT_TIMEOUT,
        ),
        "max_output": _coerce_int(
            step.get("max_output"),
            DEFAULT_MAX_OUTPUT,
        ),
    }


def _build_missing_command_error(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Construit un step d'erreur explicite si la commande est absente.

    On NE met PAS de placeholder silencieux. On retourne un step qui
    échouera clairement, avec un marqueur `_validation_error` pour
    que l'executor puisse logger la cause racine.
    """
    return {
        "type": "execute",
        "tool": "run_command",
        "command": "false",   # `false` retourne toujours 1 (échec explicite)
        "timeout": 5,
        "max_output": 256,
        "_validation_error": (
            "Missing 'command' field in execute step"
        ),
    }


# ---------------------------------------------------------------------------
# COMMAND EXTRACTION
# ---------------------------------------------------------------------------

def _extract_command(step: dict[str, Any]) -> str:
    """
    Extrait la commande du step.

    Cherche dans l'ordre : `command`, `content`, `instructions`.
    Retourne une chaîne vide si rien n'est trouvé.
    """
    for key in ("command", "content", "instructions"):
        value = step.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    return ""


# ---------------------------------------------------------------------------
# TEST COMMAND DETECTION
# ---------------------------------------------------------------------------

def _is_test_command(command: str) -> bool:
    """
    Détecte si une commande est un lancement de tests.

    Reconnaît : pytest, python -m pytest, unittest, nose, tox, nox.
    Ne reconnaît PAS : `pytest --version` (c'est une commande
    d'information, pas un lancement de tests).
    """
    cmd_lower = command.strip().lower()

    if not any(
        cmd_lower.startswith(prefix)
        for prefix in _TEST_COMMAND_PREFIXES
    ):
        return False

    # Cas particulier : `pytest --version` n'est pas un lancement
    parts = cmd_lower.split()
    if len(parts) == 2 and parts[1] in _PYTEST_OPTIONS_WITHOUT_PATH:
        return False

    return True


def _convert_to_run_tests(
    step: dict[str, Any],
    command: str,
) -> dict[str, Any]:
    """
    Convertit une commande de test en step run_tests.

    Extrait le path depuis la commande si possible, sinon utilise
    le path du step, sinon `DEFAULT_PATH`.
    """
    path = (
        _extract_test_path(command)
        or step.get("path")
        or DEFAULT_PATH
    )

    return {
        "type": "execute",
        "tool": "run_tests",
        "path": path,
        "timeout": _coerce_int(
            step.get("timeout"),
            DEFAULT_TIMEOUT,
        ),
        "max_output": _coerce_int(
            step.get("max_output"),
            DEFAULT_MAX_OUTPUT,
        ),
    }

def _extract_test_path(command: str) -> str | None:
    """
    Extrait un chemin de test depuis une commande pytest.

    Exemples :
        "pytest tests/unit/"           → "tests/unit/"
        "pytest tests/test_*.py"       → "tests/test_*.py"
        "pytest -v tests/"             → "tests/"
        "python -m pytest tests/"      → "tests/"
        "python -m pytest"             → None
        "pytest"                       → None
        "pytest -v"                    → None
        "pytest --version"             → None
    """
    # Mots-clés qui ne sont JAMAIS des paths
    ignored_tokens: frozenset[str] = frozenset({
        "python", "python3",
        "pytest", "unittest", "nose", "tox", "nox",
        "-m", "-p", "-c",
    })

    parts = command.split()

    for part in parts:
        # Ignorer les mots-clés connus
        if part in ignored_tokens:
            continue

        # Ignorer les flags (--xxx ou -x)
        if part.startswith("-"):
            continue

        # Ignorer les valeurs numériques
        if part.isdigit():
            continue

        # Un chemin contient un slash, un point, ou est un nom
        # de fichier/dossier qui n'est pas un mot réservé
        if "/" in part or "." in part:
            return part

        # Accepte un identifiant simple (ex: "tests") mais PAS
        # les mots réservés déjà filtrés
        if part.isidentifier():
            return part

    return None

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _coerce_int(
    value: Any,
    default: int,
) -> int:
    """Convertit en int de manière sûre."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


__all__ = ["validate_execute"]
