# tools/patch/apply_patch/command_runner.py

from __future__ import annotations

import asyncio

from forgecode.core.logger import LoggerManager

from .constants import (
    LOG_TOOL_NAME,
    PATCH_BASE_COMMAND,
    PATCH_TIMEOUT_SECONDS,
)


logger = LoggerManager.get_logger(__name__)


async def _run_single(
    dry_run: bool,
    temp_path: str,
    cwd: str,
) -> tuple[int, str, str]:
    """
    Exécute la commande `patch` (dry-run ou réel).

    Returns:
        (returncode, stdout, stderr)
    """
    command = list(PATCH_BASE_COMMAND)

    if dry_run:
        command.append("--dry-run")

    command.extend(["-i", temp_path])

    logger.debug(
        "🔧 [%s] Running command: %s",
        LOG_TOOL_NAME,
        command,
    )

    proc = await asyncio.create_subprocess_exec(
        *command,
        cwd=cwd,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(),
            timeout=PATCH_TIMEOUT_SECONDS,
        )

    except asyncio.TimeoutError:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
        await proc.wait()
        raise

    return (
        proc.returncode if proc.returncode is not None else -1,
        stdout.decode("utf-8", errors="replace").strip(),
        stderr.decode("utf-8", errors="replace").strip(),
    )


async def run_patch_command(
    temp_path: str,
    cwd: str,
) -> tuple[str, int, str, str]:
    """
    Lance le patch en dry-run puis en réel.

    Returns:
        (phase, returncode, stdout, stderr)

        phase ∈ {"dry-run", "apply"}
        Si dry-run a échoué, la phase "apply" n'est pas exécutée :
        on retourne quand même un tuple valide avec returncode != 0.
    """
    # --- DRY RUN ---
    returncode, stdout_text, stderr_text = await _run_single(
        dry_run=True,
        temp_path=temp_path,
        cwd=cwd,
    )

    if returncode != 0:
        logger.error(
            "🚨 [%s] Patch dry-run failed (returncode=%s): %s",
            LOG_TOOL_NAME,
            returncode,
            stderr_text or stdout_text,
        )
        return ("dry-run", returncode, stdout_text, stderr_text)

    # --- REAL APPLICATION ---
    returncode, stdout_text, stderr_text = await _run_single(
        dry_run=False,
        temp_path=temp_path,
        cwd=cwd,
    )

    if returncode != 0:
        logger.error(
            "🚨 [%s] Patch failed (returncode=%s): %s",
            LOG_TOOL_NAME,
            returncode,
            stderr_text or stdout_text,
        )
        return ("apply", returncode, stdout_text, stderr_text)

    logger.info(
        "[%s] 🔍 Patch applied successfully",
        LOG_TOOL_NAME,
    )

    return ("apply", 0, stdout_text, stderr_text)
