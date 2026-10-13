# benchmarks/agentic/sandbox/__init__.py

"""
Sandbox d'exécution pour le benchmark agentique.

Package découpé en sous-modules :
    - constants     : DEFAULT_TIMEOUT_S, rlimits, noms, regex
    - result        : SandboxResult
    - markdown      : strip_markdown
    - environ       : rlimits, env, python
    - pytest_runner : _run_pytest, _parse_external_score
    - core          : run_code_sync, run_code

L'API publique reste identique à l'ancien module sandbox.py.
"""

from __future__ import annotations

from .constants import DEFAULT_TIMEOUT_S
from .core import run_code, run_code_sync
from .markdown import strip_markdown
from .result import SandboxResult

__all__ = [
    "SandboxResult",
    "run_code",
    "run_code_sync",
    "strip_markdown",
    "DEFAULT_TIMEOUT_S",
]
