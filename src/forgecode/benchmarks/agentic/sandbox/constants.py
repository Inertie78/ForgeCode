# benchmarks/agentic/sandbox/constants.py

"""Constantes de la sandbox."""

from __future__ import annotations

import re

DEFAULT_TIMEOUT_S = 10.0

# Limites OS appliquées au sous-processus via preexec_fn
RLIMIT_CPU_S = 15
RLIMIT_AS_BYTES = 2 * 1024 * 1024 * 1024
RLIMIT_FSIZE_BYTES = 64 * 1024 * 1024

SOLUTION_FILENAME = "solution.py"
TEST_FILENAME = "test_solution.py"
EXTERNAL_TEST_FILENAME = "test_external.py"

# Regex markdown
_MARKDOWN_BLOCK_RE = re.compile(
    r"^\s*```(?:python|py)?\s*\n(.*?)\n\s*```\s*$",
    re.DOTALL | re.IGNORECASE,
)

_LEADING_LANG_RE = re.compile(
    r"^\s*(?:python|py)\s*\n",
    re.IGNORECASE,
)

# Regex parsing pytest
_PYTEST_PASSED_RE = re.compile(r"(\d+)\s+passed")
_PYTEST_FAILED_RE = re.compile(r"(\d+)\s+failed")
_PYTEST_ERROR_RE = re.compile(r"(\d+)\s+error")
