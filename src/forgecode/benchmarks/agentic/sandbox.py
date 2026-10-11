# benchmarks/agentic/sandbox.py

"""
Sandbox d'exécution pour le benchmark agentique.

Exécute du code Python généré par un LLM, accompagné de ses tests
pytest, dans un sous-processus isolé.

Responsabilités :
    - écrire code + tests dans un tmpdir jetable
    - lancer pytest dans un sous-processus avec timeout SIGKILL
    - appliquer des rlimits OS (CPU, AS, FSIZE)
    - stripper le markdown résiduel (mais le signaler)
    - retourner un SandboxResult typé

Ne fait pas :
    - le scoring du code (voir scorer.py)
    - l'orchestration du workflow (voir workflow_llm.py)
    - l'appel LLM (voir roles.py)

Design :
    - isolation par sous-processus, PAS par namespace
    - imports stdlib autorisés (isolation OS uniquement)
    - timeout par exécution (10 s par défaut)
    - timed_out séparé de error (propriété du run ≠ bug du code)
    - TemporaryDirectory pour cleanup garanti
    - pytest -q -p no:cacheprovider pour ne pas polluer le tmpdir
    - 2 runs pytest : test_solution.py (LLM) + test_external.py (vérité terrain)
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from forgecode.benchmarks.agentic.power_monitor import measure_power


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_TIMEOUT_S = 10.0

# Limites OS appliquées au sous-processus via preexec_fn
RLIMIT_CPU_S = 15           # CPU time (secondes)
RLIMIT_AS_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB adresse space
RLIMIT_FSIZE_BYTES = 64 * 1024 * 1024     # 64 MB par fichier écrit

SOLUTION_FILENAME = "solution.py"
TEST_FILENAME = "test_solution.py"
EXTERNAL_TEST_FILENAME = "test_external.py"

# Regex : bloc ```python ... ``` ou ``` ... ```
_MARKDOWN_BLOCK_RE = re.compile(
    r"^\s*```(?:python|py)?\s*\n(.*?)\n\s*```\s*$",
    re.DOTALL | re.IGNORECASE,
)

# Ligne "python" ou "py" seule au début (LLM qui garde le langage
# après strip markdown)
_LEADING_LANG_RE = re.compile(
    r"^\s*(?:python|py)\s*\n",
    re.IGNORECASE,
)

# ============================================================================
# PARSING PYTEST — ratio granulaire des tests externes (#31-bis)
# ============================================================================

_PYTEST_PASSED_RE = re.compile(r"(\d+)\s+passed")
_PYTEST_FAILED_RE = re.compile(r"(\d+)\s+failed")
_PYTEST_ERROR_RE = re.compile(r"(\d+)\s+error")


def _parse_external_score(output: str) -> Optional[float]:
    """
    Extrait le ratio de tests passés depuis la sortie pytest.

    Ex :
        "17 passed, 7 failed"       → 17/24 ≈ 0.708
        "24 passed"                 → 1.0
        "0 passed, 24 failed"       → 0.0

    Args:
        output: sortie pytest brute

    Returns:
        Ratio ∈ [0, 1], ou None si aucun test détecté.
    """
    if not output:
        return None

    passed = 0
    failed = 0
    errors = 0

    if m := _PYTEST_PASSED_RE.search(output):
        passed = int(m.group(1))
    if m := _PYTEST_FAILED_RE.search(output):
        failed = int(m.group(1))
    if m := _PYTEST_ERROR_RE.search(output):
        errors = int(m.group(1))

    total = passed + failed + errors
    if total == 0:
        return None

    return passed / total


# ---------------------------------------------------------------------------
# RÉSULTAT
# ---------------------------------------------------------------------------


@dataclass
class SandboxResult:
    """Résultat d'une exécution en sandbox."""

    passed: bool
    exit_code: int
    stdout: str
    stderr: str
    duration_s: float
    timed_out: bool = False
    error: Optional[str] = None
    markdown_stripped: bool = False
    external_passed: Optional[bool] = None
    external_score: Optional[float] = None
    external_output: str = ""
    external_error: Optional[str] = None
    power_wh: Optional[float] = None           # ← NOUVEAU (énergie totale Wh)
    power_details: Optional[dict] = None       # ← NOUVEAU (détails GPU/CPU)

    def to_dict(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "duration_s": round(self.duration_s, 3),
            "timed_out": self.timed_out,
            "error": self.error,
            "markdown_stripped": self.markdown_stripped,
            "external_passed": self.external_passed,
            "external_score": self.external_score,
            "external_output": self.external_output,
            "external_error": self.external_error,
            "power_wh": self.power_wh,           # ← NOUVEAU
            "power_details": self.power_details, # ← NOUVEAU
        }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def strip_markdown(text: str) -> tuple[str, bool]:
    """
    Nettoie une réponse LLM pour la rendre exécutable.

    Traite :
        1. Bloc markdown englobant : ```python ... ```
        2. Mot de langage résiduel en début : "python\\n..."
        3. Espaces superflus en début/fin

    Returns:
        (texte_nettoyé, a_été_modifié)
    """
    stripped = text.strip()
    modified = False

    # 1. Bloc markdown englobant
    match = _MARKDOWN_BLOCK_RE.match(stripped)
    if match:
        stripped = match.group(1).strip()
        modified = True

    # 2. Mot de langage résiduel ("python" seul en début, suivi d'un \n)
    lang_match = _LEADING_LANG_RE.match(stripped)
    if lang_match:
        stripped = stripped[lang_match.end():]
        modified = True

    if modified:
        return stripped, True
    return text, False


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
                resource.RLIMIT_FSIZE, (RLIMIT_FSIZE_BYTES, RLIMIT_FSIZE_BYTES)
            )
        except Exception:  # noqa: BLE001
            pass

    return _preexec


def _clean_env() -> dict[str, str]:
    """Environnement minimal pour le sous-processus (pas de PYTHONPATH hérité)."""
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "LC_ALL": os.environ.get("LC_ALL", "C.UTF-8"),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }
    # Conserver le venv si actif (indispensable pour pytest)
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


def _run_pytest(
    tmpdir: Path,
    test_filename: str,
    timeout_s: float,
) -> tuple[bool, int, str, str, bool, Optional[str], float]:
    """
    Lance pytest sur un fichier de test dans le sandbox.

    Returns:
        (passed, exit_code, stdout, stderr, timed_out, error, duration_s)
    """
    cmd = [
        _python_executable(),
        "-I",
        "-m",
        "pytest",
        test_filename,
        "-q",
        "--no-header",
        "-p",
        "no:cacheprovider",
    ]

    start = time.perf_counter()
    timed_out = False
    exit_code = -1
    stdout = ""
    stderr = ""
    error: Optional[str] = None

    try:
        proc = subprocess.run(  # noqa: S603
            cmd,
            cwd=tmpdir,
            env=_clean_env(),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
            preexec_fn=_make_preexec_fn(),
        )
        exit_code = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        error = f"Timeout after {timeout_s}s"
        stdout = (
            (exc.stdout or b"").decode("utf-8", "replace")
            if isinstance(exc.stdout, bytes)
            else (exc.stdout or "")
        )
        stderr = (
            (exc.stderr or b"").decode("utf-8", "replace")
            if isinstance(exc.stderr, bytes)
            else (exc.stderr or "")
        )
    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"

    duration_s = time.perf_counter() - start
    passed = (not timed_out) and exit_code == 0 and error is None
    return passed, exit_code, stdout, stderr, timed_out, error, duration_s


# ---------------------------------------------------------------------------
# EXÉCUTION
# ---------------------------------------------------------------------------


def run_code_sync(  # pylint: disable=too-many-locals
    code: str,
    tests: str,
    external_tests: str = "",
    timeout_s: float = DEFAULT_TIMEOUT_S,
    *,
    strip_markdown_flag: bool = True,
    extra_files: Optional[dict[str, str]] = None,
) -> SandboxResult:
    """
    Exécute code + tests dans un sous-processus isolé.

    Args:
        code                : code Python généré par le LLM
        tests               : tests pytest générés par le LLM
        external_tests      : tests externes (vérité terrain), optionnel
        timeout_s           : timeout par exécution (SIGKILL)
        strip_markdown_flag : stripper un éventuel bloc markdown
        extra_files         : dict {nom_fichier: contenu} additionnels

    Returns:
        SandboxResult avec `passed` (tests LLM), `external_passed`
        (tests externes), `external_score` (ratio), et `power_wh`.
    """
    md_code = False
    md_tests = False

    if strip_markdown_flag:
        code, md_code = strip_markdown(code)
        tests, md_tests = strip_markdown(tests)

    markdown_stripped = md_code or md_tests

    tmpdir_path = tempfile.mkdtemp(prefix="forgecode_bench_")
    try:
        tmpdir = Path(tmpdir_path)
        (tmpdir / SOLUTION_FILENAME).write_text(code, encoding="utf-8")
        (tmpdir / TEST_FILENAME).write_text(tests, encoding="utf-8")

        if extra_files:
            for name, content in extra_files.items():
                target = tmpdir / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

        # ═══════════════════════════════════════════════════════════════
        # MESURE DE PUISSANCE AUTOUR DE TOUTE L'EXÉCUTION
        # ═══════════════════════════════════════════════════════════════
        with measure_power() as power:
            # --- Run 1 : tests générés (LLM) ---
            (
                passed,
                exit_code,
                stdout,
                stderr,
                timed_out,
                error,
                duration_s,
            ) = _run_pytest(tmpdir, TEST_FILENAME, timeout_s)

            # --- Run 2 : tests externes (si présents) ---
            external_passed: Optional[bool] = None
            external_score: Optional[float] = None
            external_output: str = ""
            external_error: Optional[str] = None

            if external_tests:
                (tmpdir / EXTERNAL_TEST_FILENAME).write_text(
                    external_tests, encoding="utf-8"
                )
                (
                    external_passed,
                    _ext_exit,
                    external_output,
                    _ext_stderr,
                    _ext_timeout,
                    external_error,
                    _ext_duration,
                ) = _run_pytest(tmpdir, EXTERNAL_TEST_FILENAME, timeout_s)

                # Calculer le ratio granulaire (#31-bis)
                external_score = _parse_external_score(external_output)

        return SandboxResult(
            passed=passed,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            duration_s=duration_s,
            timed_out=timed_out,
            error=error,
            markdown_stripped=markdown_stripped,
            external_passed=external_passed,
            external_score=external_score,
            external_output=external_output,
            external_error=external_error,
            power_wh=power.total_wh,
            power_details=power.to_dict(),
        )
    finally:
        shutil.rmtree(tmpdir_path, ignore_errors=True)

async def run_code(
    code: str,
    tests: str,
    external_tests: str = "",
    timeout_s: float = DEFAULT_TIMEOUT_S,
    *,
    strip_markdown_flag: bool = True,
    extra_files: Optional[dict[str, str]] = None,
) -> SandboxResult:
    """
    Wrapper async de run_code_sync (via asyncio.to_thread).

    Utilisé par workflow_llm.py et workflow_orch.py.
    """
    return await asyncio.to_thread(
        run_code_sync,
        code,
        tests,
        external_tests,
        timeout_s,
        strip_markdown_flag=strip_markdown_flag,
        extra_files=extra_files,
    )

__all__ = [
    "SandboxResult",
    "run_code",
    "run_code_sync",
    "strip_markdown",
    "DEFAULT_TIMEOUT_S",
]
