# tools/system/run_pylint/output.py

"""Préparation et troncature de la sortie brute pylint."""

from __future__ import annotations


TRUNCATION_MARKER = "\n...[truncated]..."


def prepare_output(
    stdout: str,
    stderr: str,
    max_output: int,
) -> tuple[str, str, bool]:
    """
    Découpe et tronque stdout/stderr.

    Retourne :
        (stdout_tronqué, stderr_tronqué, truncated)
    """
    stdout, stdout_trunc = _truncate(stdout, max_output)
    stderr, stderr_trunc = _truncate(stderr, max_output)

    return stdout, stderr, (stdout_trunc or stderr_trunc)


def _truncate(text: str, max_output: int) -> tuple[str, bool]:
    """Tronque un texte si nécessaire."""
    if len(text) <= max_output:
        return text, False
    return text[:max_output] + TRUNCATION_MARKER, True


__all__ = ["prepare_output", "TRUNCATION_MARKER"]
