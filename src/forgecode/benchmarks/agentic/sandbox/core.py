# benchmarks/agentic/sandbox/core.py

"""Point d'entrée : run_code_sync + run_code."""

from __future__ import annotations

import asyncio
import shutil
import tempfile
from pathlib import Path
from typing import Optional

from forgecode.benchmarks.agentic.power_monitor import measure_power

from .constants import (
    DEFAULT_TIMEOUT_S,
    EXTERNAL_TEST_FILENAME,
    SOLUTION_FILENAME,
    TEST_FILENAME,
)
from .markdown import strip_markdown
from .pytest_runner import _parse_external_score, _run_pytest
from .result import SandboxResult


def _prepare_tmpdir(
    code: str,
    tests: str,
    extra_files: Optional[dict[str, str]],
) -> str:
    """Crée le tmpdir et écrit code + tests + fichiers additionnels."""
    tmpdir_path = tempfile.mkdtemp(prefix="forgecode_bench_")
    tmpdir = Path(tmpdir_path)

    (tmpdir / SOLUTION_FILENAME).write_text(code, encoding="utf-8")
    (tmpdir / TEST_FILENAME).write_text(tests, encoding="utf-8")

    if extra_files:
        for name, content in extra_files.items():
            target = tmpdir / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

    return tmpdir_path


def _run_external_tests(
    tmpdir: Path,
    external_tests: str,
    timeout_s: float,
) -> tuple[Optional[bool], Optional[float], str, Optional[str]]:
    """
    Lance les tests externes s'ils sont fournis.

    Returns:
        (external_passed, external_score, external_output, external_error)
    """
    if not external_tests:
        return None, None, "", None

    (tmpdir / EXTERNAL_TEST_FILENAME).write_text(
        external_tests, encoding="utf-8"
    )
    (
        ext_passed,
        _ext_exit,
        ext_output,
        _ext_stderr,
        _ext_timeout,
        ext_error,
        _ext_duration,
    ) = _run_pytest(tmpdir, EXTERNAL_TEST_FILENAME, timeout_s)

    ext_score = _parse_external_score(ext_output)
    return ext_passed, ext_score, ext_output, ext_error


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
    tmpdir_path = _prepare_tmpdir(code, tests, extra_files)

    try:
        tmpdir = Path(tmpdir_path)

        with measure_power() as power:
            (
                passed, exit_code, stdout, stderr,
                timed_out, error, duration_s,
            ) = _run_pytest(tmpdir, TEST_FILENAME, timeout_s)

            (
                external_passed,
                external_score,
                external_output,
                external_error,
            ) = _run_external_tests(tmpdir, external_tests, timeout_s)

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
