# sandbox/process_limits.py

"""Process resource limits for sandboxed subprocesses.

Factorized from ``benchmarks/agentic/sandbox/environ.py`` and made
reusable for any subprocess launched by ForgeCode tools.

Provides:

- :class:`ProcessLimits`   — frozen dataclass (cpu_s, mem_bytes, fsize_bytes)
- :func:`apply_limits`     — best-effort ``resource.setrlimit``
- :func:`make_preexec`     — returns a callable for ``preexec_fn``

Design notes:

- Silently falls back on systems where ``resource`` is unavailable
  (macOS, Windows) or where ``setrlimit`` is restricted. A tool
  failing because it could not set a limit is worse than a tool
  running slightly above the limit.
- No I/O, no logging: pure limit application.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class ProcessLimits:
    """Immutable resource limits for a subprocess.

    Attributes:
        cpu_s: Maximum CPU time in seconds (RLIMIT_CPU).
        mem_bytes: Maximum address space in bytes (RLIMIT_AS).
        fsize_bytes: Maximum file size in bytes (RLIMIT_FSIZE).
    """

    cpu_s: int = 15
    mem_bytes: int = 2 * 1024**3       # 2 GiB
    fsize_bytes: int = 64 * 1024**2    # 64 MiB


def apply_limits(limits: ProcessLimits) -> None:
    """Apply ``limits`` to the current process (best-effort).

    Silently ignores failures on platforms where ``resource`` is
    unavailable or ``setrlimit`` is restricted.
    """
    try:
        import resource  # local import: unavailable on Windows

        resource.setrlimit(
            resource.RLIMIT_CPU, (limits.cpu_s, limits.cpu_s)
        )
        resource.setrlimit(
            resource.RLIMIT_AS, (limits.mem_bytes, limits.mem_bytes)
        )
        resource.setrlimit(
            resource.RLIMIT_FSIZE,
            (limits.fsize_bytes, limits.fsize_bytes),
        )
    except Exception:  # noqa: BLE001 - best-effort
        pass


def make_preexec(limits: ProcessLimits) -> Callable[[], None]:
    """Return a ``preexec_fn`` that applies ``limits`` in the child.

    The returned callable is safe to pass to :func:`subprocess.Popen`
    (``preexec_fn=make_preexec(limits)``). It never raises.
    """

    def _preexec() -> None:  # pragma: no cover (runs in the child)
        apply_limits(limits)

    return _preexec
