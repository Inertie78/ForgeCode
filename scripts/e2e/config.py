# scripts/e2e/config.py

"""Paths, constants, and timeout configuration for E2E tests.

All filesystem layout is defined here. Importing this module also
sets up `sys.path` so that `e2e.*` imports work regardless of the
current working directory.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

# Force tempfile to use /tmp/ (avoids polluting the project dir)
os.environ["TMPDIR"] = "/tmp/"
tempfile.tempdir = "/tmp/"

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent  # scripts/e2e
PROJECT_ROOT = SCRIPT_DIR.parent.parent       # project root

# Ensure `e2e.*` imports work even when invoked from scripts/.
if str(SCRIPT_DIR.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR.parent))

WORKSPACE = PROJECT_ROOT / "workspace"
FIXTURES = PROJECT_ROOT / "scripts" / "fixtures"  # outside workspace

HELLO_FIXTURE = FIXTURES / "hello.py"
HELLO_FILE = WORKSPACE / "hello.py"

REPORT_FILE = WORKSPACE / "test_report.json"

# ---------------------------------------------------------------------------
# Fixture content (hardcoded, idempotent)
# ---------------------------------------------------------------------------

LEGACY_GREET_BODY = '"Hello, " + name'

HELLO_FIXTURE_CONTENT = (
    'def greet(name: str) -> str:\n'
    '    return "Hello, " + name\n'
    '\n'
    'if __name__ == "__main__":\n'
    '    print(greet("World"))\n'
)

# ---------------------------------------------------------------------------
# Test timeout
# ---------------------------------------------------------------------------

FALLBACK_TEST_TIMEOUT_S = 600.0


def _load_test_timeout() -> float:
    """Load test timeout from RUNTIME_SETTINGS (settings.json)."""
    try:
        from forgecode.core.config import RUNTIME_SETTINGS
    except ImportError:
        return FALLBACK_TEST_TIMEOUT_S

    ollama_cfg = RUNTIME_SETTINGS.get("ollama", {})
    if not isinstance(ollama_cfg, dict):
        return FALLBACK_TEST_TIMEOUT_S

    return float(
        ollama_cfg.get("test_command_timeout_s", FALLBACK_TEST_TIMEOUT_S)
    )


TEST_COMMAND_TIMEOUT = _load_test_timeout()
