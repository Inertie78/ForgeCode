# tests/core/planning/test_example_runner.py

"""Tests for the subprocess-based example runner.

Per journal D14, these tests use *real* subprocesses with harmless,
fast commands. Mocking ``asyncio.create_subprocess_exec`` would
test the implementation, not the behaviour.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from forgecode.core.planning.example_runner import (
    run_example,
    run_examples,
)


pytestmark = pytest.mark.asyncio


async def test_run_example_success(tmp_path: Path) -> None:
    result = await run_example(
        f'"{sys.executable}" -c "print(42)"', cwd=tmp_path
    )
    assert result.exit_code == 0
    assert "42" in result.output
    assert result.duration_ms >= 0


async def test_run_example_nonzero_exit(tmp_path: Path) -> None:
    result = await run_example(
        f'"{sys.executable}" -c "import sys; sys.exit(3)"', cwd=tmp_path
    )
    assert result.exit_code == 3


async def test_run_example_command_not_found(tmp_path: Path) -> None:
    result = await run_example(
        "definitely-not-a-real-command-xyz", cwd=tmp_path
    )
    assert result.exit_code != 0
    assert "not found" in result.output.lower()


async def test_run_example_timeout(tmp_path: Path) -> None:
    result = await run_example(
        f'"{sys.executable}" -c "import time; time.sleep(5)"',
        cwd=tmp_path,
        timeout=0.2,
    )
    assert result.exit_code != 0
    assert "timeout" in result.output.lower()


async def test_run_examples_preserves_order(tmp_path: Path) -> None:
    examples = [
        f'"{sys.executable}" -c "print(1)"',
        f'"{sys.executable}" -c "print(2)"',
        f'"{sys.executable}" -c "print(3)"',
    ]
    results = await run_examples(examples, cwd=tmp_path)
    assert len(results) == 3
    assert all(r.exit_code == 0 for r in results)
    assert "1" in results[0].output
    assert "3" in results[2].output


async def test_run_examples_empty(tmp_path: Path) -> None:
    assert await run_examples([], cwd=tmp_path) == []
