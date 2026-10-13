# benchmarks/agentic/sandbox/environ.py

"""Préparation de l'environnement du sous-processus (rlimits, env, python)."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Callable

from .constants import (
    RLIMIT_AS_BYTES,
    RLIMIT_CPU_S,
    RLIMIT_FSIZE_BYTES,
)


def _make_preexec_fn() -> Callable[[], None]:
    """
    Retourne une fonction preexec_fn qui pose les rlimits.

    Sur macOS, resource.setrlimit n'est pas aussi fiable : on tolère
    l'échec silencieux.
    """

    def _preexec() -> None:  # pragma: no cover (exécuté dans le fils)
        try:
            import resource

            resource.setrlimit(
                resource.RLIMIT_CPU, (RLIMIT_CPU_S, RLIMIT_CPU_S)
            )
            resource.setrlimit(
                resource.RLIMIT_AS, (RLIMIT_AS_BYTES, RLIMIT_AS_BYTES)
            )
            resource.setrlimit(
                resource.RLIMIT_FSIZE,
                (RLIMIT_FSIZE_BYTES, RLIMIT_FSIZE_BYTES),
            )
        except Exception:  # noqa: BLE001
            pass

    return _preexec


def _clean_env() -> dict[str, str]:
    """Environnement minimal pour le sous-processus."""
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "LC_ALL": os.environ.get("LC_ALL", "C.UTF-8"),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }
    if "VIRTUAL_ENV" in os.environ:
        env["VIRTUAL_ENV"] = os.environ["VIRTUAL_ENV"]
    return env


def _python_executable() -> str:
    """Chemin du python à utiliser (venv si actif, sinon sys.executable)."""
    venv = os.environ.get("VIRTUAL_ENV")
    if venv:
        candidate = Path(venv) / "bin" / "python"
        if candidate.exists():
            return str(candidate)
    return sys.executable
