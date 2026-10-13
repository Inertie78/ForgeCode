# benchmarks/agentic/run/__init__.py

"""
CLI du benchmark agentique.

Package découpé en sous-modules :
    - errors    : CLIError
    - display   : print_*, _truncate
    - loader    : _load_*_or_raise, _filter_specs, _run_list_*
    - parser    : build_parser, _validate_args
    - llm_mode  : _execute
    - orch_mode : _execute_orch
    - main      : main

L'API publique reste identique à l'ancien module run.py.
_truncate est réexporté pour compat test_run.py (import de privé).
"""

from __future__ import annotations

import sys

from .display import (
    DESC_TRUNCATE,
    _truncate,
    print_plan,
    print_specs,
    print_summary,
    print_tasks,
)
from .errors import CLIError
from .main import main
from .orch_mode import _execute_orch
from .parser import build_parser

__all__ = [
    "CLIError",
    "main",
    "build_parser",
    "print_specs",
    "print_tasks",
    "print_plan",
    "print_summary",
    "DESC_TRUNCATE",
    "_execute_orch",
    # Réexport pour compat test_run.py (import de privé)
    "_truncate",
]


if __name__ == "__main__":
    sys.exit(main())
