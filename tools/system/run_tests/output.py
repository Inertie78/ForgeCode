# tools/system/run_tests/output.py

"""Préparation et troncature de la sortie pytest."""

from __future__ import annotations


def prepare_output(
    stdout: bytes,
    stderr: bytes,
    max_output: int,
) -> tuple[str, bool]:
    """
    Décode et tronque stdout/stderr.

    Returns:
        (raw_output, truncated)
    """
    out = stdout.decode("utf-8", errors="replace")
    err = stderr.decode("utf-8", errors="replace")

    raw_output = out

    if err:
        if raw_output:
            raw_output += "\n"
        raw_output += "[stderr]\n" + err

    if len(raw_output) <= max_output:
        return raw_output, False

    return (
        raw_output[:max_output] + "\n...[truncated]...",
        True,
    )


__all__ = ["prepare_output"]
