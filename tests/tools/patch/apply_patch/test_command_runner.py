# tests/tools/patch/apply_patch/test_command_runner.py

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from forgecode.tools.patch.apply_patch.command_runner import run_patch_command


# ---------------------------------------------------------------------------
# Succès
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_success():
    """Dry-run OK + apply OK."""
    with patch(
        "forgecode.tools.patch.apply_patch.command_runner._run_single",
        new=AsyncMock(side_effect=[
            (0, "checking patch", ""),
            (0, "applied", ""),
        ]),
    ):
        phase, returncode, _stdout, _stderr = await run_patch_command(
            temp_path="/tmp/x.patch",
            cwd="/tmp",
        )

    assert phase == "apply"
    assert returncode == 0
    assert _stdout == "applied"


# ---------------------------------------------------------------------------
# Échec dry-run
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_dry_run_failure():
    """Dry-run échoue → apply non tenté."""
    with patch(
        "forgecode.tools.patch.apply_patch.command_runner._run_single",
        new=AsyncMock(return_value=(1, "", "patch failed")),
    ):
        phase, returncode, _stdout, _stderr = await run_patch_command(
            temp_path="/tmp/x.patch",
            cwd="/tmp",
        )

    assert phase == "dry-run"
    assert returncode == 1
    assert _stderr == "patch failed"


# ---------------------------------------------------------------------------
# Échec apply
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_apply_failure():
    """Dry-run OK puis apply échoue."""
    with patch(
        "forgecode.tools.patch.apply_patch.command_runner._run_single",
        new=AsyncMock(side_effect=[
            (0, "", ""),
            (1, "", "apply error"),
        ]),
    ):
        phase, returncode, _stdout, _stderr = await run_patch_command(
            temp_path="/tmp/x.patch",
            cwd="/tmp",
        )

    assert phase == "apply"
    assert returncode == 1
    assert _stderr == "apply error"


# ---------------------------------------------------------------------------
# Timeout
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_timeout_propagates():
    with patch(
        "forgecode.tools.patch.apply_patch.command_runner._run_single",
        new=AsyncMock(side_effect=asyncio.TimeoutError()),
    ):
        with pytest.raises(asyncio.TimeoutError):
            await run_patch_command(
                temp_path="/tmp/x.patch",
                cwd="/tmp",
            )
